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


class PhpService:
    """Manage the PHP built-in development server."""

    WATCH_INTERVAL = 1.0

    def __init__(
        self,
        post_message: MessageCallback | None = None,
    ) -> None:
        self.config_dir = settings.config_dir / "php"
        self.config_dir.mkdir(parents=True, exist_ok=True)

        self.pid_file = self.config_dir / "process.pid"
        self.log_file = self.config_dir / "server.log"
        self.router_file = self.config_dir / "router.php"

        self._settings_watch_stop = threading.Event()
        self._settings_watch_thread: threading.Thread | None = None

        self._settings_snapshot: str | None = None
        self._restart_lock = threading.Lock()

        self._install_router_sample()

        self.process = ProcessManager(
            pid_file=self.pid_file,
            log_file=self.log_file,
            command=self.command or "php",
            service="php",
            post_message=post_message,
        )

        # Start watching immediately, even when PHP is stopped.
        self._start_settings_watcher()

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
    def router_enabled(self) -> bool:
        return bool(settings.get("php.router_enabled", True))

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
        address = self.host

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

        candidates: list[Path] = []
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
    def default_ini_path(self) -> Path | None:
        """Return the default PHP INI file path detected by PHP."""
        match = re.search(
            r"Loaded Configuration File:\s*(.+)",
            self.configs,
        )

        if not match:
            return None

        value = match.group(1).strip().strip("\"'")
        if value.lower() == "(none)":
            return None
        return Path(value).expanduser().resolve()

    @property
    def ini_path(self) -> Path | None:
        """Return configured PHP INI path or the default detected path."""
        value = settings.get("php.ini")
        if value:
            value = str(value).strip().strip("\"'")
            if value:
                path = Path(value).expanduser()

                if not path.is_absolute():
                    path = self.document_root / path
                return path.resolve()
        return self.default_ini_path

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

    @staticmethod
    def _get_router_sample() -> Path:
        """Return bundled router sample path."""
        return Path(__file__).resolve().parent.parent / "data" / "php" / "router.php"

    def _install_router_sample(self) -> None:
        """Install bundled router if the managed copy is missing."""
        sample = self._get_router_sample()

        if not sample.is_file():
            raise FileNotFoundError(f"Bundled PHP router sample not found: {sample}")

        if not self.router_file.is_file():
            self._sync_router_sample(force=True)

    def _sync_router_sample(self, force: bool = False) -> bool:
        """Synchronize bundled router with the configuration directory."""
        sample = self._get_router_sample()

        if not sample.is_file():
            raise FileNotFoundError(f"Bundled PHP router sample not found: {sample}")

        if not force and self.router_file.is_file():
            if sample.read_bytes() == self.router_file.read_bytes():
                return False

        temporary_file = self.router_file.with_name(f".{self.router_file.name}.tmp")

        try:
            shutil.copy2(sample, temporary_file)
            temporary_file.replace(self.router_file)
        finally:
            temporary_file.unlink(missing_ok=True)

        return True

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
    # Settings watcher
    # ---------------------------------------------------------

    def _get_settings_snapshot(self) -> str:
        """Return a stable snapshot of PHP settings."""
        keys = (
            "host",
            "port",
            "document_root",
            "dashboard_path",
            "phpmyadmin_path",
            "temp_path",
            "ini",
            "router",
            "router_enabled",
            "auto_start",
            "ssl",
        )

        snapshot = {key: settings.get(f"php.{key}") for key in keys}

        return json.dumps(
            snapshot,
            sort_keys=True,
            default=str,
        )

    def _watch_settings(self, stop_event: threading.Event) -> None:
        """Watch PHP settings and bundled router changes."""
        while not stop_event.wait(self.WATCH_INTERVAL):
            try:
                current_snapshot = self._get_settings_snapshot()

                settings_changed = (
                    self._settings_snapshot is not None
                    and current_snapshot != self._settings_snapshot
                )

                # Router synchronization is independent of router_enabled.
                router_changed = self._sync_router_sample()

                # Update snapshot even when PHP is stopped.
                self._settings_snapshot = current_snapshot

                if not self.is_running():
                    continue

                # Settings always affect the running server.
                # Router changes affect it only when the managed router is used.
                managed_router_is_active = (
                    self.router_enabled and self.router == self.router_file.resolve()
                )

                if settings_changed or (router_changed and managed_router_is_active):
                    self._restart_from_watcher()

            except (OSError, ValueError, TypeError):
                continue

    def _start_settings_watcher(self) -> None:
        """Start watching PHP settings and the bundled router."""
        if self._settings_watch_thread and self._settings_watch_thread.is_alive():
            return

        self._settings_snapshot = self._get_settings_snapshot()
        self._settings_watch_stop = threading.Event()

        self._settings_watch_thread = threading.Thread(
            target=self._watch_settings,
            args=(self._settings_watch_stop,),
            name="php-settings-watcher",
            daemon=True,
        )

        self._settings_watch_thread.start()

    def _stop_settings_watcher(self) -> None:
        """Stop the PHP settings watcher."""
        self._settings_watch_stop.set()

        thread = self._settings_watch_thread

        if thread and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=2)

        self._settings_watch_thread = None

    def _restart_from_watcher(self) -> None:
        """Restart PHP after detecting relevant changes."""
        with self._restart_lock:
            if not self.is_running():
                return

            if not self.process.stop(timeout=15):
                return

            self.start()

    # ---------------------------------------------------------
    # Server command
    # ---------------------------------------------------------

    def build_command(self) -> list[str]:
        """Build PHP built-in server command."""
        command = self.command

        if not command:
            raise RuntimeError("PHP executable was not found.")

        document_root = self.document_root

        if not document_root.is_dir():
            raise NotADirectoryError(f"Document root does not exist: {document_root}")

        if not 1 <= self.port <= 65535:
            raise ValueError(f"Invalid PHP server port: {self.port}")

        args = [command]

        ini_file = self.ini_path
        if ini_file:
            if not ini_file.is_file():
                raise FileNotFoundError(f"PHP INI file does not exist: {ini_file}")
            args.extend(["-c", str(ini_file)])

        args.extend(
            [
                "-S",
                self.address,
                "-t",
                str(document_root),
            ]
        )

        if self.router_enabled:
            router = self.router

            if not router.is_file():
                raise FileNotFoundError(f"PHP router file does not exist: {router}")

            args.append(str(router))

        return args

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

    def start(self) -> bool:
        """Start PHP built-in server."""
        if self.is_running():
            self.refresh_status()
            return True

        # Always synchronize before starting.
        self._sync_router_sample()

        command = self.build_command()

        self.process.start(
            args=command[1:],
            cwd=self.document_root,
        )

        return self.is_running()

    def stop(self, timeout: int = 15) -> bool:
        """Stop PHP server without stopping the settings watcher."""
        return self.process.stop(timeout=timeout)

    def restart(self, timeout: int = 15) -> bool:
        """Restart PHP built-in server."""
        if not self.stop(timeout=timeout):
            return False

        return self.start()

    def close(self) -> None:
        """Release background resources when the application exits."""
        self._stop_settings_watcher()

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
