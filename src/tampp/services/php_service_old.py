from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path

from tampp.config import settings
from tampp.core import Collection
from tampp.models import ServerStatus
from tampp.services.process import MessageCallback, ProcessManager


class PhpServiceOld:
    """Manage the PHP built-in development server."""

    def __init__(
        self,
        post_message: MessageCallback | None = None,
    ) -> None:
        self.config_dir = settings.config_dir / "php"
        self.config_dir.mkdir(parents=True, exist_ok=True)

        self.pid_file = self.config_dir / "process.pid"
        self.log_file = self.config_dir / "server.log"
        self.router_file = self.config_dir / "router.php"

        self._router_watch_stop = threading.Event()
        self._router_watch_thread: threading.Thread | None = None
        self._install_router_sample()

        self.process = ProcessManager(
            pid_file=self.pid_file,
            log_file=self.log_file,
            command=self.command or "php",
            service="php",
            post_message=post_message,
        )

    # ---------------------------------------------------------
    # Settings
    # ---------------------------------------------------------

    @property
    def name(self) -> str:
        return "php"

    @property
    def host(self) -> str:
        return str(settings.get("php.host") or "0.0.0.0")

    @property
    def port(self) -> int:
        try:
            return int(settings.get("php.port") or 8000)
        except (TypeError, ValueError):
            return 8000

    @property
    def document_root(self) -> Path:
        value = settings.get("php.document_root")

        if not value:
            value = Path.cwd()

        return Path(str(value)).expanduser().resolve()

    @property
    def dashboard_path(self) -> Path:
        """Return resolved dashboard directory."""
        value = settings.get("php.dashboard_path")

        if not value:
            value = self.document_root / "dashboard"

        path = Path(str(value)).expanduser()

        if not path.is_absolute():
            path = self.document_root / path

        return path.resolve()

    @property
    def phpmyadmin_path(self) -> Path:
        """Return resolved phpMyAdmin directory."""
        value = settings.get("php.phpmyadmin_path")

        if not value:
            value = self.dashboard_path / "phpmyadmin"

        path = Path(str(value)).expanduser()

        if not path.is_absolute():
            path = self.document_root / path

        return path.resolve()

    @property
    def temp_path(self) -> Path:
        """Return resolved temporary directory."""
        value = settings.get("php.temp_path")

        if not value:
            value = self.dashboard_path / "temp"

        path = Path(str(value)).expanduser()

        if not path.is_absolute():
            path = self.document_root / path

        return path.resolve()

    @property
    def router(self) -> Path:
        """Return the configured PHP router path."""
        return self._resolve_router(settings.get("php.router"))

    @property
    def address(self) -> str:
        address = f"{self.host}"
        if self.port and self.port != 80:
            address += f":{self.port}"
        return address

    @property
    def protocol(self) -> str:
        ssl = bool(settings.get("php.ssl"))
        return "https://" if ssl else "http://"

    @property
    def url(self) -> str:
        return f"{self.protocol}{self.address}"

    @property
    def dashboard_url(self) -> str:
        return f"{self.url}/dashboard"

    @property
    def info_url(self) -> str:
        return f"{self.url}/phpinfo"

    @property
    def phpmyadmin_url(self) -> str:
        return f"{self.url}/phpmyadmin"

    # ---------------------------------------------------------
    # PHP executable
    # ---------------------------------------------------------

    @property
    def command(self) -> str | None:
        """Return the PHP executable path."""
        return self._find_php()

    @property
    def available(self) -> bool:
        """Check whether PHP is installed."""
        return self.command is not None

    @staticmethod
    def _find_php() -> str | None:
        """Find PHP executable across supported platforms."""
        executable = "php.exe" if os.name == "nt" else "php"

        found = shutil.which(executable)

        if found:
            return str(Path(found).resolve())

        candidates = []
        prefix = os.getenv("PREFIX")

        if prefix:
            candidates.append(Path(prefix) / "bin" / executable)

        if sys.platform == "darwin":
            candidates.extend(
                [
                    Path("/opt/homebrew/bin/php"),
                    Path("/usr/local/bin/php"),
                    Path("/opt/local/bin/php"),
                ]
            )

        elif os.name == "nt":
            candidates.extend(
                [
                    Path("C:/php/php.exe"),
                    Path("C:/tools/php/php.exe"),
                    Path("C:/xampp/php/php.exe"),
                    Path("C:/laragon/bin/php/php.exe"),
                ]
            )

        else:
            candidates.extend(
                [
                    Path("/usr/bin/php"),
                    Path("/usr/local/bin/php"),
                    Path("/bin/php"),
                ]
            )

        for candidate in candidates:
            if candidate.is_file():
                return str(candidate.resolve())

        return None

    # ---------------------------------------------------------
    # PHP information
    # ---------------------------------------------------------

    @property
    def version(self) -> str | None:
        """Return installed PHP version."""
        command = self.command

        if not command:
            return None

        try:
            result = subprocess.run(
                [command, "-v"],
                capture_output=True,
                text=True,
                check=True,
                timeout=5,
            )

            output = result.stdout or result.stderr
            match = re.search(r"PHP\s+([\d.]+)", output)

            return match.group(1) if match else None

        except (
            OSError,
            subprocess.TimeoutExpired,
            subprocess.CalledProcessError,
        ):
            return None

    @property
    def configs(self) -> str:
        """Return PHP configuration file information."""
        command = self.command

        if not command:
            return ""

        try:
            result = subprocess.run(
                [command, "--ini"],
                capture_output=True,
                text=True,
                check=True,
                timeout=5,
            )

            return result.stdout

        except (
            OSError,
            subprocess.TimeoutExpired,
            subprocess.CalledProcessError,
        ):
            return ""

    @property
    def ini_path(self) -> Path | None:
        """Return loaded PHP INI file path."""
        match = re.search(
            r"Loaded Configuration File:\s*(.+)",
            self.configs,
        )

        if not match:
            return None

        value = match.group(1).strip()

        if value.lower() == "(none)":
            return None

        return Path(value).expanduser()

    @property
    def ini_all(self) -> Collection:
        """Return all loaded PHP INI directives."""
        command = self.command

        if not command:
            return Collection()

        script = "echo json_encode(ini_get_all(null, false));"

        try:
            result = subprocess.run(
                [command, "-r", script],
                capture_output=True,
                text=True,
                check=True,
                timeout=5,
            )

            data = json.loads(result.stdout)

            return Collection(data)

        except (
            OSError,
            subprocess.TimeoutExpired,
            subprocess.CalledProcessError,
            json.JSONDecodeError,
            TypeError,
        ):
            return Collection()

    def ini_get(self, key: str, default=None):
        """Return a PHP INI directive value."""
        return self.ini_all.get(key, default)

    # ---------------------------------------------------------
    # Router
    # ---------------------------------------------------------

    # @staticmethod
    # def _get_router_sample() -> Path:
    #     """Return bundled router sample path."""
    #     return Path(__file__).resolve().parent.parent / "data" / "php" / "router.php"

    # def _install_router_sample(self) -> None:
    #     """Install router sample without overwriting user changes."""
    #     if self.router_file.is_file():
    #         return

    #     sample = self._get_router_sample()

    #     if not sample.is_file():
    #         raise FileNotFoundError(f"Bundled PHP router sample not found: {sample}")

    #     shutil.copy2(sample, self.router_file)

    # def _resolve_router(self, value: str | None) -> Path:
    #     """Resolve configured router path."""
    #     if not value or str(value).strip().lower() == "default":
    #         return self.router_file.resolve()

    #     document_root = str(self.document_root)
    #     router_value = str(value).strip()

    #     router_value = router_value.replace(
    #         "${document_root}",
    #         document_root,
    #     )
    #     router_value = router_value.replace(
    #         "{document_root}",
    #         document_root,
    #     )
    #     router_value = router_value.replace(
    #         "$document_root",
    #         document_root,
    #     )

    #     path = Path(router_value).expanduser()

    #     if not path.is_absolute():
    #         path = self.document_root / path

    #     return path.resolve()

    # ---------------------------------------------------------
    # Router
    # ---------------------------------------------------------

    @staticmethod
    def _get_router_sample() -> Path:
        """Return bundled router sample path."""
        return Path(__file__).resolve().parent.parent / "data" / "php" / "router.php"

    def _install_router_sample(self) -> None:
        """Install bundled router if the configured copy does not exist."""
        sample = self._get_router_sample()

        if not sample.is_file():
            raise FileNotFoundError(f"Bundled PHP router sample not found: {sample}")

        if not self.router_file.is_file():
            self._sync_router_sample(force=True)

    def _sync_router_sample(self, force: bool = False) -> bool:
        """Synchronize the bundled router with the configuration directory."""
        sample = self._get_router_sample()

        if not sample.is_file():
            raise FileNotFoundError(f"Bundled PHP router sample not found: {sample}")

        if not force and self.router_file.is_file():
            source_stat = sample.stat()
            target_stat = self.router_file.stat()

            if (
                source_stat.st_mtime_ns == target_stat.st_mtime_ns
                and source_stat.st_size == target_stat.st_size
            ):
                return False

        temporary_file = self.router_file.with_name(f".{self.router_file.name}.tmp")

        try:
            shutil.copy2(sample, temporary_file)
            temporary_file.replace(self.router_file)
        finally:
            temporary_file.unlink(missing_ok=True)

        return True

    def _watch_router(self, stop_event: threading.Event) -> None:
        """Watch the bundled router and synchronize changes."""
        while not stop_event.wait(1.0):
            try:
                self._sync_router_sample()
            except OSError:
                continue

    def _start_router_watcher(self) -> None:
        """Start watching the bundled router when using the default router."""
        if self.router != self.router_file.resolve():
            return

        if self._router_watch_thread and self._router_watch_thread.is_alive():
            return

        self._router_watch_stop = threading.Event()

        self._router_watch_thread = threading.Thread(
            target=self._watch_router,
            args=(self._router_watch_stop,),
            name="php-router-watcher",
            daemon=True,
        )

        self._router_watch_thread.start()

    def _stop_router_watcher(self) -> None:
        """Stop the router watcher."""
        self._router_watch_stop.set()

        if self._router_watch_thread and self._router_watch_thread.is_alive():
            self._router_watch_thread.join(timeout=2)

        self._router_watch_thread = None

    def _resolve_router(self, value: str | None) -> Path:
        """Resolve configured router path."""
        if not value or str(value).strip().lower() == "default":
            return self.router_file.resolve()

        document_root = str(self.document_root)
        router_value = str(value).strip()

        router_value = router_value.replace(
            "${document_root}",
            document_root,
        )
        router_value = router_value.replace(
            "{document_root}",
            document_root,
        )
        router_value = router_value.replace(
            "$document_root",
            document_root,
        )

        path = Path(router_value).expanduser()

        if not path.is_absolute():
            path = self.document_root / path

        return path.resolve()

    # ---------------------------------------------------------
    # Server command
    # ---------------------------------------------------------

    def build_command(self) -> list[str]:
        """Build PHP built-in server command."""
        command = self.command

        if not command:
            raise RuntimeError("PHP executable was not found.")

        document_root = self.document_root
        router = self.router

        if not document_root.is_dir():
            raise NotADirectoryError(f"Document root does not exist: {document_root}")

        if not 1 <= self.port <= 65535:
            raise ValueError(f"Invalid PHP server port: {self.port}")

        if not router.is_file():
            raise FileNotFoundError(f"PHP router file does not exist: {router}")

        return [
            command,
            "-S",
            self.address,
            "-t",
            str(document_root),
            str(router),
        ]

    # ---------------------------------------------------------
    # Status
    # ---------------------------------------------------------
    @property
    def status(self) -> ServerStatus:
        """Return current PHP server status."""
        return self.process.status

    def is_running(self) -> bool:
        """Check whether PHP process is running."""
        return self.process.is_running()

    @property
    def pid(self) -> int | None:
        """Return managed process PID."""
        return self.process.pid

    def refresh_status(self) -> None:
        """Publish the current status if it has changed."""
        self.process.refresh_status()

    # ---------------------------------------------------------
    # Process actions
    # ---------------------------------------------------------

    # def start(self) -> bool:
    #     """Start PHP built-in server."""
    #     if self.is_running():
    #         self.refresh_status()
    #         return True

    #     command = self.build_command()

    #     self.process.start(
    #         args=command[1:],
    #         cwd=self.document_root,
    #     )

    #     return self.is_running()

    # def stop(self, timeout: int = 15) -> bool:
    #     """Stop PHP server process."""
    #     return self.process.stop(timeout=timeout)

    def start(self) -> bool:
        """Start PHP built-in server."""
        if self.is_running():
            self.refresh_status()
            return True

        self._sync_router_sample()

        command = self.build_command()

        self.process.start(
            args=command[1:],
            cwd=self.document_root,
        )

        if self.is_running():
            self._start_router_watcher()

        return self.is_running()

    def stop(self, timeout: int = 15) -> bool:
        """Stop PHP server process."""
        self._stop_router_watcher()
        return self.process.stop(timeout=timeout)

    def restart(self, timeout: int = 15) -> bool:
        """Restart PHP built-in server."""
        if not self.stop(timeout=timeout):
            return False

        return self.start()

    # ---------------------------------------------------------
    # Waiting
    # ---------------------------------------------------------

    def wait_until_started(self, timeout: float = 10) -> bool:
        """Wait until PHP process starts."""
        return self.process.wait_until_started(
            timeout=timeout,
        )

    def wait_until_stopped(self, timeout: float = 10) -> bool:
        """Wait until PHP process stops."""
        return self.process.wait_until_stopped(
            timeout=timeout,
        )

    # ---------------------------------------------------------
    # Logs
    # ---------------------------------------------------------

    def logs(self, lines: int = 100) -> list[str]:
        """Return recent PHP server log lines."""
        return self.process.logs(lines=lines)

    def clear_logs(self) -> None:
        """Clear PHP server logs."""
        self.process.clear_logs()
