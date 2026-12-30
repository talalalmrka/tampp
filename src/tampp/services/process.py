from __future__ import annotations

import csv
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

from pathlib import Path
from typing import (
    Callable,
    Dict,
    List,
    Optional,
    Sequence,
    Union,
)

from textual.message import Message

from tampp.messages import ServerStatusChanged
from tampp.models import ServerStatus


Command = Union[str, Sequence[str]]
MessageCallback = Callable[[Message], bool]


class ProcessManager:
    """Manage a detached system process and publish status changes."""

    def __init__(
        self,
        pid_file: Path,
        log_file: Path,
        command: Command,
        aliases: Optional[Sequence[str]] = None,
        service: str = "process",
        post_message: Optional[MessageCallback] = None,
    ) -> None:
        self.pid_file = Path(pid_file)
        self.log_file = Path(log_file)

        if isinstance(command, str):
            executable = command
        else:
            if not command:
                raise ValueError("Command cannot be empty.")

            executable = command[0]

        executable_path = Path(executable).expanduser()

        if not executable_path.is_absolute():
            found = shutil.which(str(executable_path))

            if found:
                executable_path = Path(found)

        self.command = str(executable_path.resolve())
        self.command_name = Path(self.command).stem.lower()

        default_aliases = {
            self.command_name,
        }

        self.aliases = {
            Path(alias).stem.lower() for alias in (aliases or [])
        } | default_aliases

        self.service = service
        self._post_message = post_message

        self._lock = threading.RLock()
        self._process: Optional[subprocess.Popen] = None

        self._pending = False
        self._last_status: Optional[ServerStatus] = None
        self._last_pid: Optional[int] = None

    # ---------------------------------------------------------
    # Status and events
    # ---------------------------------------------------------

    @property
    def status(self) -> ServerStatus:
        """Return the current process status."""
        if self._pending:
            return ServerStatus.PENDING

        if self.is_running():
            return ServerStatus.ON

        return ServerStatus.OFF

    def _notify_status(self) -> None:
        """Publish status changes without duplicate messages."""
        with self._lock:
            pid = self.pid

            if self._pending:
                status = ServerStatus.PENDING
            elif pid is not None:
                status = ServerStatus.ON
            else:
                status = ServerStatus.OFF

            if status == self._last_status and pid == self._last_pid:
                return

            if self._post_message is None:
                return

            message = ServerStatusChanged(
                service=self.service,
                status=status,
                pid=pid,
            )

            if self._post_message(message):
                self._last_status = status
                self._last_pid = pid

    def _set_pending(self, value: bool) -> None:
        """Update pending state and publish changes."""
        self._pending = value
        self._notify_status()

    def refresh_status(self) -> None:
        """Publish changes detected outside the manager."""
        self._notify_status()

    # ---------------------------------------------------------
    # PID management
    # ---------------------------------------------------------

    @property
    def pid(self) -> Optional[int]:
        """Return the managed process PID if it is still valid."""
        with self._lock:
            pid = self._read_pid()

            if pid is None:
                return None

            if self._process is not None:
                if self._process.pid == pid:
                    if self._process.poll() is not None:
                        self._process = None
                        self.clear_pid()
                        return None

            if self.is_our_process(pid):
                return pid

            self.clear_pid()
            return None

    def _read_pid(self) -> Optional[int]:
        """Read the PID from the PID file."""
        try:
            value = self.pid_file.read_text(
                encoding="utf-8",
            ).strip()

            pid = int(value)

            return pid if pid > 0 else None

        except (OSError, ValueError):
            return None

    def _write_pid(self, pid: int) -> None:
        """Write the PID atomically."""
        self.pid_file.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        fd, temporary_path = tempfile.mkstemp(
            prefix=self.pid_file.name,
            dir=str(self.pid_file.parent),
            text=True,
        )

        try:
            with os.fdopen(
                fd,
                "w",
                encoding="utf-8",
            ) as file:
                file.write(str(pid))
                file.flush()
                os.fsync(file.fileno())

            os.replace(
                temporary_path,
                self.pid_file,
            )

        except Exception:
            try:
                os.unlink(temporary_path)
            except OSError:
                pass

            raise

    def clear_pid(self) -> None:
        """Remove the PID file."""
        try:
            self.pid_file.unlink()
        except FileNotFoundError:
            pass

    def current_pid(self) -> Optional[int]:
        """Return the current valid PID."""
        return self.pid

    def is_running(self) -> bool:
        """Check whether the managed process is running."""
        return self.pid is not None

    # ---------------------------------------------------------
    # Process identification
    # ---------------------------------------------------------

    @staticmethod
    def _process_exists(pid: int) -> bool:
        """Check whether a process exists."""
        if pid <= 0:
            return False

        if os.name == "nt":
            try:
                result = subprocess.run(
                    [
                        "tasklist",
                        "/FI",
                        f"PID eq {pid}",
                        "/FO",
                        "CSV",
                        "/NH",
                    ],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )

                for row in csv.reader(result.stdout.splitlines()):
                    if len(row) >= 2 and row[1].isdigit() and int(row[1]) == pid:
                        return True

                return False

            except (OSError, subprocess.SubprocessError):
                return False

        try:
            os.kill(pid, 0)
            return True

        except ProcessLookupError:
            return False

        except PermissionError:
            return True

        except OSError:
            return False

    @staticmethod
    def _get_process_name(pid: int) -> Optional[str]:
        """Get the executable name of a running process."""
        if sys.platform.startswith("linux"):
            proc_exe = Path("/proc") / str(pid) / "exe"

            try:
                return proc_exe.resolve(
                    strict=True,
                ).name.lower()

            except OSError:
                pass

            cmdline = Path("/proc") / str(pid) / "cmdline"

            try:
                value = cmdline.read_bytes().split(
                    b"\0",
                    1,
                )[0]

                if value:
                    return Path(os.fsdecode(value)).name.lower()

            except OSError:
                pass

        if os.name == "nt":
            try:
                result = subprocess.run(
                    [
                        "tasklist",
                        "/FI",
                        f"PID eq {pid}",
                        "/FO",
                        "CSV",
                        "/NH",
                    ],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )

                for row in csv.reader(result.stdout.splitlines()):
                    if len(row) >= 2 and row[1].isdigit() and int(row[1]) == pid:
                        return Path(row[0]).stem.lower()

            except (OSError, subprocess.SubprocessError):
                pass

            return None

        try:
            result = subprocess.run(
                [
                    "ps",
                    "-p",
                    str(pid),
                    "-o",
                    "comm=",
                ],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )

            value = result.stdout.strip()

            if value:
                return Path(value).name.lower()

        except (OSError, subprocess.SubprocessError):
            pass

        return None

    def is_our_process(self, pid: int) -> bool:
        """Check whether the PID matches a managed executable."""
        if not self._process_exists(pid):
            return False

        name = self._get_process_name(pid)

        if not name:
            return False

        return Path(name).stem.lower() in self.aliases

    # ---------------------------------------------------------
    # Process actions
    # ---------------------------------------------------------

    def start(
        self,
        args: Optional[Sequence[str]] = None,
        cwd: Optional[Path] = None,
        env: Optional[Dict[str, str]] = None,
    ) -> int:
        """Start the process in the background."""
        with self._lock:
            existing_pid = self.current_pid()

            if existing_pid is not None:
                self._notify_status()
                return existing_pid

            self._set_pending(True)

            try:
                if not Path(self.command).is_file():
                    raise FileNotFoundError(self.command)

                self.pid_file.parent.mkdir(
                    parents=True,
                    exist_ok=True,
                )

                self.log_file.parent.mkdir(
                    parents=True,
                    exist_ok=True,
                )

                command = [self.command]

                if args:
                    command.extend(str(arg) for arg in args)

                process_env = os.environ.copy()

                if env:
                    process_env.update(env)

                with self.log_file.open("ab") as log:
                    popen_options = {
                        "args": command,
                        "stdin": subprocess.DEVNULL,
                        "stdout": log,
                        "stderr": subprocess.STDOUT,
                        "cwd": str(cwd) if cwd else None,
                        "env": process_env,
                        "close_fds": True,
                    }

                    if os.name == "nt":
                        popen_options["creationflags"] = (
                            subprocess.DETACHED_PROCESS
                            | subprocess.CREATE_NEW_PROCESS_GROUP
                        )
                    else:
                        popen_options["start_new_session"] = True

                    process = subprocess.Popen(**popen_options)

                self._process = process

                try:
                    self._write_pid(process.pid)

                except Exception:
                    process.terminate()
                    self._process = None
                    raise

                return process.pid

            finally:
                self._set_pending(False)

    def stop(self, timeout: float = 15.0) -> bool:
        """Stop the managed process."""
        with self._lock:
            pid = self.current_pid()

            if pid is None:
                self.clear_pid()
                self._notify_status()
                return True

            self._set_pending(True)

            try:
                try:
                    if os.name == "nt":
                        subprocess.run(
                            [
                                "taskkill",
                                "/PID",
                                str(pid),
                                "/T",
                            ],
                            capture_output=True,
                            text=True,
                            timeout=10,
                            check=False,
                        )
                    else:
                        os.kill(pid, signal.SIGTERM)

                except ProcessLookupError:
                    self.clear_pid()
                    self._process = None
                    return True

                except PermissionError as exc:
                    raise PermissionError(
                        f"Permission denied while stopping process {pid}."
                    ) from exc

                if self.wait_until_stopped(
                    pid=pid,
                    timeout=timeout,
                ):
                    self.clear_pid()
                    self._process = None
                    return True

                if os.name == "nt":
                    subprocess.run(
                        [
                            "taskkill",
                            "/PID",
                            str(pid),
                            "/T",
                            "/F",
                        ],
                        capture_output=True,
                        text=True,
                        timeout=10,
                        check=False,
                    )

                    if self.wait_until_stopped(
                        pid=pid,
                        timeout=5,
                    ):
                        self.clear_pid()
                        self._process = None
                        return True

                return False

            finally:
                self._set_pending(False)

    def restart(
        self,
        args: Optional[Sequence[str]] = None,
        cwd: Optional[Path] = None,
        env: Optional[Dict[str, str]] = None,
        timeout: float = 15.0,
    ) -> int:
        """Restart the managed process."""
        with self._lock:
            if not self.stop(timeout=timeout):
                raise RuntimeError(f"Failed to stop {self.service}.")

            return self.start(
                args=args,
                cwd=cwd,
                env=env,
            )

    # ---------------------------------------------------------
    # Waiting
    # ---------------------------------------------------------

    def wait_until_started(
        self,
        timeout: float = 10.0,
    ) -> bool:
        """Wait until the process can be identified."""
        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:
            if self.is_running():
                return True

            time.sleep(0.2)

        return self.is_running()

    def wait_until_stopped(
        self,
        pid: Optional[int] = None,
        timeout: float = 15.0,
    ) -> bool:
        """Wait until the process exits."""
        target_pid = pid or self.pid

        if target_pid is None:
            return True

        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:
            if self._process is not None and self._process.pid == target_pid:
                if self._process.poll() is not None:
                    return True

            if not self._process_exists(target_pid):
                return True

            time.sleep(0.2)

        if (
            self._process is not None
            and self._process.pid == target_pid
            and self._process.poll() is not None
        ):
            return True

        return not self._process_exists(target_pid)

    # ---------------------------------------------------------
    # Logs
    # ---------------------------------------------------------

    def logs(self, lines: int = 100) -> List[str]:
        """Return the latest log lines."""
        if lines <= 0:
            return []

        try:
            with self.log_file.open(
                "r",
                encoding="utf-8",
                errors="replace",
            ) as file:
                return file.readlines()[-lines:]

        except FileNotFoundError:
            return []

    def clear_logs(self) -> None:
        """Clear the process log file."""
        self.log_file.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.log_file.write_text(
            "",
            encoding="utf-8",
        )
