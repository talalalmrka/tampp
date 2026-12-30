from __future__ import annotations

import re
import shutil
import tarfile
import tempfile
import threading
import urllib.request

from pathlib import Path
from typing import Callable, Optional

from tampp.config import settings
from tampp.models import InstallStatus


ProgressCallback = Callable[[InstallStatus, float, str], None]


class InstallationCancelled(Exception):
    """Raised when the user cancels installation."""


class PhpMyAdminService:
    """Manage a local phpMyAdmin installation."""

    # DOWNLOAD_URL = (
    #     "https://www.phpmyadmin.net/downloads/phpMyAdmin-latest-all-languages.tar.gz"
    # )
    DOWNLOAD_URL = "http://localhost:8080/phpMyAdmin-latest-all-languages.tar.gz"
    CHUNK_SIZE = 64 * 1024

    def __init__(self, config_dir: Optional[Path] = None) -> None:
        self.config_dir = Path(config_dir or settings.config_dir).expanduser().resolve()

        self.install_dir = self.config_dir / "phpmyadmin"
        self.version_file = self.install_dir / "version.txt"
        self._install_lock = threading.Lock()
        self._status = InstallStatus.INSTALLED if self.installed else InstallStatus.IDLE

    @property
    def installed(self) -> bool:
        return (self.install_dir / "index.php").is_file()

    @property
    def version(self) -> Optional[str]:
        if not self.installed:
            return None

        try:
            return self.version_file.read_text(encoding="utf-8").strip() or None
        except OSError:
            return None

    @property
    def status(self) -> InstallStatus:
        return self._status

    def install(
        self,
        on_progress: Optional[ProgressCallback] = None,
        cancel_event: Optional[threading.Event] = None,
    ) -> str:
        """Install or replace phpMyAdmin after staging the new release."""

        if not self._install_lock.acquire(blocking=False):
            raise RuntimeError("An installation is already running.")

        try:
            return self._install(
                on_progress,
                cancel_event or threading.Event(),
            )
        except InstallationCancelled:
            self._status = InstallStatus.CANCELLED
            raise
        except Exception:
            self._status = InstallStatus.FAILED
            raise
        finally:
            self._install_lock.release()

    def _install(
        self,
        on_progress: Optional[ProgressCallback],
        cancel_event: threading.Event,
    ) -> str:
        def check_cancelled() -> None:
            if cancel_event.is_set():
                raise InstallationCancelled()

        def report(
            status: InstallStatus,
            percent: float,
            message: str,
        ) -> None:
            self._status = status

            if on_progress is not None:
                on_progress(status, percent, message)

        self.config_dir.mkdir(parents=True, exist_ok=True)

        with tempfile.TemporaryDirectory(
            prefix=".phpmyadmin-",
            dir=str(self.config_dir),
        ) as temp_dir:
            staging = Path(temp_dir)
            archive_path = staging / "download.tar.gz"
            extracted = staging / "extracted"
            extracted.mkdir()

            check_cancelled()
            report(
                InstallStatus.DOWNLOADING,
                0,
                "Downloading phpMyAdmin...",
            )

            request = urllib.request.Request(
                self.DOWNLOAD_URL,
                headers={"User-Agent": "Tampp"},
            )

            with urllib.request.urlopen(request, timeout=30) as response:
                total = int(response.headers.get("Content-Length") or 0)
                downloaded = 0

                with archive_path.open("wb") as output:
                    while True:
                        check_cancelled()
                        chunk = response.read(self.CHUNK_SIZE)

                        if not chunk:
                            break

                        output.write(chunk)
                        downloaded += len(chunk)

                        percent = min(downloaded / total * 80, 80) if total else 0

                        message = f"{downloaded / 1024**2:.1f} MB"

                        if total:
                            message += f" / {total / 1024**2:.1f} MB"

                        report(
                            InstallStatus.DOWNLOADING,
                            percent,
                            message,
                        )

                if total and downloaded != total:
                    raise RuntimeError("The download was incomplete.")

            check_cancelled()
            report(
                InstallStatus.EXTRACTING,
                80,
                "Extracting files...",
            )

            with tarfile.open(archive_path, "r:gz") as archive:
                members = archive.getmembers()
                total_members = len(members)

                for index, member in enumerate(members, start=1):
                    check_cancelled()

                    target = (extracted / member.name).resolve()

                    try:
                        target.relative_to(extracted.resolve())
                    except ValueError:
                        raise ValueError("Unsafe archive path.")

                    if member.isdir():
                        target.mkdir(parents=True, exist_ok=True)

                    elif member.isfile():
                        target.parent.mkdir(parents=True, exist_ok=True)

                        source_file = archive.extractfile(member)

                        if source_file is None:
                            raise RuntimeError("Invalid archive member.")

                        with source_file, target.open("wb") as output:
                            while True:
                                check_cancelled()
                                chunk = source_file.read(self.CHUNK_SIZE)

                                if not chunk:
                                    break

                                output.write(chunk)

                    else:
                        raise ValueError("Unsupported archive member.")

                    percent = 80 + 15 * index / total_members if total_members else 95

                    report(
                        InstallStatus.EXTRACTING,
                        percent,
                        f"Extracting {index}/{total_members}",
                    )

            roots = [
                path
                for path in extracted.iterdir()
                if path.is_dir() and path.name.startswith("phpMyAdmin-")
            ]

            if len(roots) != 1 or not (roots[0] / "index.php").is_file():
                raise RuntimeError("Invalid phpMyAdmin archive.")

            source = roots[0]

            match = re.fullmatch(
                r"phpMyAdmin-(\d+\.\d+\.\d+)-all-languages",
                source.name,
            )

            if not match:
                raise RuntimeError("Could not determine release version.")

            version = match.group(1)

            # old_config = self.install_dir / "config.inc.php"

            # if old_config.is_file():
            #     shutil.copy2(
            #         old_config,
            #         source / "config.inc.php",
            #     )
            old_config = self.install_dir / "config.inc.php"
            if old_config.is_file():
                shutil.copy2(old_config, source / "config.inc.php")

            self._ensure_config_file(source)

            check_cancelled()
            report(
                InstallStatus.INSTALLING,
                95,
                "Replacing installation...",
            )

            self.install_dir.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            backup = staging / "previous-phpmyadmin"
            had_previous = self.install_dir.exists()

            if had_previous:
                self.install_dir.rename(backup)

            try:
                source.rename(self.install_dir)

                version_temp = staging / "version.txt"
                version_temp.write_text(version, encoding="utf-8")
                version_temp.replace(self.version_file)

            except Exception:
                if self.install_dir.exists():
                    shutil.rmtree(self.install_dir)

                if had_previous and backup.exists():
                    backup.rename(self.install_dir)

                raise

            report(
                InstallStatus.INSTALLED,
                100,
                "Installation completed.",
            )

            return version

    def uninstall(self) -> None:
        """Remove the phpMyAdmin installation."""

        if not self._install_lock.acquire(blocking=False):
            raise RuntimeError("An installation is already running.")

        try:
            if self.install_dir.is_symlink():
                self.install_dir.unlink()
            elif self.install_dir.is_dir():
                shutil.rmtree(self.install_dir)
            elif self.install_dir.exists():
                self.install_dir.unlink()
                self._status = InstallStatus.IDLE

        except Exception:
            self._status = InstallStatus.FAILED
            raise

        finally:
            self._install_lock.release()

    def _ensure_config_file(self, source: Path) -> None:
        """Create the configuration file from the sample if it does not exist."""

        config_file = source / "config.inc.php"
        sample_file = source / "config.sample.inc.php"

        if config_file.is_file():
            return

        if not sample_file.is_file():
            raise FileNotFoundError(
                f"phpMyAdmin sample configuration not found: {sample_file}"
            )

        shutil.copy2(sample_file, config_file)
