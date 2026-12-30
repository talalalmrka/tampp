from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys

from functools import cached_property
from pathlib import Path
from typing import List, Optional

from tampp.config import settings
from tampp.models import ServerStatus
from tampp.services.process import MessageCallback, ProcessManager


class MariaDBService:
    """Discover and manage a local MariaDB server."""

    COMMAND_NAMES = (
        "mariadbd",
        "mysqld",
        "mariadbd.exe",
        "mysqld.exe",
    )

    def __init__(
        self,
        datadir: Optional[Path] = None,
        startup_timeout: float = 10.0,
        shutdown_timeout: float = 15.0,
        post_message: Optional[MessageCallback] = None,
    ) -> None:
        self.config_dir = settings.config_dir / "mariadb"
        self.config_dir.mkdir(parents=True, exist_ok=True)

        self.process_pid_file = self.config_dir / "process.pid"
        self.server_pid_file = self.config_dir / "server.pid"
        self.log_file = self.config_dir / "server.log"

        self.startup_timeout = startup_timeout
        self.shutdown_timeout = shutdown_timeout
        self.post_message = post_message

        self._command = self._find_command()

        self.datadir: Optional[Path] = (
            Path(datadir).expanduser().resolve()
            if datadir is not None
            else self._find_datadir()
        )

        self.process: Optional[ProcessManager] = None

        if self._command is not None:
            self.process = ProcessManager(
                pid_file=self.process_pid_file,
                log_file=self.log_file,
                command=self._command,
                aliases=("mariadbd", "mysqld"),
                service="mariadb",
                post_message=self.post_message,
            )

    # ---------------------------------------------------------
    # Properties
    # ---------------------------------------------------------

    @property
    def name(self) -> str:
        return "mariadb"

    @property
    def command(self) -> Optional[str]:
        """Return the discovered MariaDB executable."""

        return self._command

    @property
    def available(self) -> bool:
        """Check whether MariaDB was discovered."""

        return self._command is not None

    # ---------------------------------------------------------
    # Executable discovery
    # ---------------------------------------------------------

    @classmethod
    def _find_command(cls) -> Optional[str]:
        """Find the MariaDB server executable."""

        for name in cls.COMMAND_NAMES:
            command = shutil.which(name)

            if command:
                return str(Path(command).resolve())

        candidates: List[Path] = []

        if sys.platform == "darwin":
            candidates.extend(
                [
                    Path("/opt/homebrew/opt/mariadb/bin/mariadbd"),
                    Path("/usr/local/opt/mariadb/bin/mariadbd"),
                    Path("/opt/homebrew/opt/mariadb/bin/mysqld"),
                    Path("/usr/local/opt/mariadb/bin/mysqld"),
                    Path("/opt/homebrew/opt/mysql/bin/mysqld"),
                    Path("/usr/local/opt/mysql/bin/mysqld"),
                ]
            )

        elif os.name == "nt":
            program_files = Path(
                os.environ.get(
                    "ProgramFiles",
                    "C:/Program Files",
                )
            )

            candidates.extend(
                [
                    program_files / "MariaDB" / "bin" / "mariadbd.exe",
                    program_files / "MariaDB" / "bin" / "mysqld.exe",
                ]
            )

            for root in (
                program_files,
                Path("C:/Program Files (x86)"),
            ):
                if root.is_dir():
                    candidates.extend(root.glob("MariaDB*/bin/mariadbd.exe"))
                    candidates.extend(root.glob("MariaDB*/bin/mysqld.exe"))

        else:
            candidates.extend(
                [
                    Path("/usr/sbin/mariadbd"),
                    Path("/usr/sbin/mysqld"),
                    Path("/usr/bin/mariadbd"),
                    Path("/usr/bin/mysqld"),
                    Path("/usr/local/sbin/mariadbd"),
                    Path("/usr/local/sbin/mysqld"),
                    Path("/usr/local/bin/mariadbd"),
                    Path("/usr/local/bin/mysqld"),
                ]
            )

        for candidate in candidates:
            if candidate.is_file():
                return str(candidate.resolve())

        return None

    def _find_print_defaults(self) -> Optional[str]:
        """Find the MariaDB my_print_defaults executable."""

        names = (
            "my_print_defaults.exe",
            "my_print_defaults",
        )

        if self._command:
            command_dir = Path(self._command).parent

            for name in names:
                candidate = command_dir / name

                if candidate.is_file():
                    return str(candidate)

        for name in names:
            found = shutil.which(name)

            if found:
                return found

        return None

    # ---------------------------------------------------------
    # Data directory discovery
    # ---------------------------------------------------------

    def _read_config_datadir(self) -> Optional[Path]:
        """Read datadir from MariaDB configuration groups."""

        defaults_command = self._find_print_defaults()

        if not defaults_command:
            return None

        groups = [
            "mysqld",
            "server",
            "mariadb",
            "mariadbd",
        ]

        try:
            result = subprocess.run(
                [defaults_command, *groups],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )

        except (OSError, subprocess.SubprocessError):
            return None

        if result.returncode != 0:
            return None

        datadir: Optional[str] = None

        for line in result.stdout.splitlines():
            line = line.strip()

            if line.startswith("--datadir="):
                datadir = line.split("=", 1)[1].strip().strip("\"'")

        if not datadir:
            return None

        return Path(datadir).expanduser().resolve()

    def _find_datadir(self) -> Optional[Path]:
        """Discover the MariaDB data directory."""

        configured = self._read_config_datadir()

        if configured is not None:
            return configured

        candidates: List[Path] = []

        if sys.platform == "darwin":
            candidates.extend(
                [
                    Path("/opt/homebrew/var/mysql"),
                    Path("/usr/local/var/mysql"),
                ]
            )

        elif os.name == "nt":
            if self._command:
                command_dir = Path(self._command).parent

                candidates.extend(
                    [
                        command_dir.parent / "data",
                        command_dir / "data",
                    ]
                )

        else:
            candidates.extend(
                [
                    Path("/var/lib/mysql"),
                    Path("/var/mysql"),
                    Path("/usr/local/var/mysql"),
                    Path.home() / "var/mysql",
                ]
            )

        for candidate in candidates:
            if candidate.is_dir():
                return candidate.resolve()

        if candidates:
            return candidates[0]

        return None

    # ---------------------------------------------------------
    # Version
    # ---------------------------------------------------------

    @cached_property
    def version(self) -> str | None:
        if not self._command:
            return None

        try:
            result = subprocess.run(
                [self._command, "--version"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )

            output = result.stdout or result.stderr
            match = re.search(r"\bVer\s+(\d+\.\d+\.\d+)", output)

            return match.group(1) if match else None

        except (OSError, subprocess.TimeoutExpired):
            return None

    # ---------------------------------------------------------
    # Process information
    # ---------------------------------------------------------
    @property
    def pid(self) -> Optional[int]:
        """Return the PID managed by Tampp."""

        if self.process is None:
            return None

        return self.process.pid

    def server_pid(self) -> Optional[int]:
        """Return the PID reported by MariaDB itself."""

        try:
            value = self.server_pid_file.read_text(
                encoding="utf-8",
            ).strip()

            pid = int(value)

            return pid if pid > 0 else None

        except (OSError, ValueError):
            return None

    @property
    def status(self) -> ServerStatus:
        """Return the current service status."""

        if self.process is None:
            return ServerStatus.OFF

        return self.process.status

    def refresh_status(self) -> ServerStatus:
        """Refresh the process status and publish any changes."""

        if self.process is None:
            return ServerStatus.OFF

        return self.process.refresh_status()

    def is_running(self) -> bool:
        """Check whether MariaDB is running."""

        return self.status == ServerStatus.ON

    # ---------------------------------------------------------
    # Server PID file
    # ---------------------------------------------------------

    def _clear_server_pid(self) -> None:
        """Remove the MariaDB PID file if the managed process is stopped."""

        if self.process is not None and self.process.is_running():
            return

        try:
            self.server_pid_file.unlink()

        except FileNotFoundError:
            pass

    # ---------------------------------------------------------
    # Service lifecycle
    # ---------------------------------------------------------
    def start(self) -> bool:
        """Start MariaDB in the background."""

        if self.process is None or not self._command:
            raise FileNotFoundError("MariaDB server executable was not found.")

        if self.status == ServerStatus.PENDING:
            return False

        if self.process.is_running():
            return True

        if self.datadir is None:
            raise FileNotFoundError("MariaDB data directory could not be discovered.")

        if not self.datadir.is_dir():
            raise FileNotFoundError(
                "MariaDB data directory does not exist: {}".format(self.datadir)
            )

        self._clear_server_pid()

        args = [
            "--datadir={}".format(self.datadir),
            "--pid-file={}".format(self.server_pid_file),
        ]

        if (
            sys.platform.startswith("linux")
            and hasattr(os, "geteuid")
            and os.geteuid() == 0
        ):
            args.append("--user=root")

        self.process.start(
            args=args,
            cwd=self.datadir,
        )

        if not self.process.wait_until_started(
            timeout=self.startup_timeout,
        ):
            self.process.stop(timeout=3)

            raise RuntimeError("MariaDB process failed to start. Check the server log.")

        return True

    def startt(self) -> bool:
        """Start MariaDB in the background."""

        if self.process is None or not self._command:
            raise FileNotFoundError("MariaDB server executable was not found.")

        if self.status == ServerStatus.PENDING:
            return False

        if self.process.is_running():
            return True

        if self.datadir is None:
            raise FileNotFoundError("MariaDB data directory could not be discovered.")

        if not self.datadir.is_dir():
            raise FileNotFoundError(
                "MariaDB data directory does not exist: {}".format(self.datadir)
            )

        self._clear_server_pid()

        args = [
            "--datadir={}".format(self.datadir),
            "--pid-file={}".format(self.server_pid_file),
        ]

        self.process.start(
            args=args,
            cwd=self.datadir,
        )

        if not self.process.wait_until_started(
            timeout=self.startup_timeout,
        ):
            self.process.stop(timeout=3)

            raise RuntimeError("MariaDB process failed to start. Check the server log.")

        return True

    def stop(self) -> bool:
        """Stop MariaDB."""

        if self.process is None:
            return True

        if self.status == ServerStatus.PENDING:
            return False

        if not self.process.is_running():
            self.process.clear_pid()
            self._clear_server_pid()
            return True

        stopped = self.process.stop(
            timeout=self.shutdown_timeout,
        )

        if stopped:
            self._clear_server_pid()

        return stopped

    def restart(self) -> bool:
        """Restart MariaDB."""

        if self.status == ServerStatus.PENDING:
            return False

        if self.is_running():
            if not self.stop():
                return False

        return self.start()

    # ---------------------------------------------------------
    # Logs
    # ---------------------------------------------------------

    def logs(self, lines: int = 100) -> List[str]:
        """Return the latest MariaDB process log lines."""

        if self.process is None:
            return []

        return self.process.logs(lines=lines)

    def clear_logs(self) -> None:
        """Clear the MariaDB process log."""

        if self.process is not None:
            self.process.clear_logs()

    # ---------------------------------------------------------
    # Wait helpers
    # ---------------------------------------------------------

    def wait_until_started(
        self,
        timeout: Optional[float] = None,
    ) -> bool:
        """Wait until the MariaDB process is running."""

        if self.process is None:
            return False

        return self.process.wait_until_started(
            timeout=(self.startup_timeout if timeout is None else timeout),
        )

    def wait_until_stopped(
        self,
        timeout: Optional[float] = None,
    ) -> bool:
        """Wait until the MariaDB process has stopped."""

        if self.process is None:
            return True

        return self.process.wait_until_stopped(
            timeout=(self.shutdown_timeout if timeout is None else timeout),
        )
