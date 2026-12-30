from __future__ import annotations

from datetime import datetime
from pathlib import Path

from rich.text import Text
from textual.app import ComposeResult
from textual.widgets import RichLog, TabPane

from tampp.widgets import BaseTabPane


class TabLog(BaseTabPane):
    """Display live logs from PHP and MariaDB services."""

    LEVEL_STYLES = {
        "INFO": "cyan",
        "SUCCESS": "green",
        "WARNING": "yellow",
        "ERROR": "bold red",
        "SERVER": "white",
        "DEBUG": "dim",
    }

    SERVICE_STYLE = "bold magenta"

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)

        self.log_files: dict[str, Path] = {}
        self.offsets: dict[str, int] = {}
        self.buffers: dict[str, str] = {}

    def compose(self) -> ComposeResult:
        yield RichLog(
            id="server-log",
            wrap=True,
            highlight=False,
            markup=False,
            max_lines=2000,
        )

    def on_mount(self) -> None:
        self._load_log_files()

        self.write_event("SYSTEM", "Log viewer started")
        self.read_logs()

        self.set_interval(0.5, self.read_logs)

    def _load_log_files(self) -> None:
        """Get log file paths from application services."""

        services = {
            "PHP": self.app.php,
            "MariaDB": self.app.mariadb,
        }

        for name, service in services.items():
            path = getattr(service, "log_file", None)

            if path is None:
                continue

            self.log_files[name] = Path(path).expanduser()
            self.offsets[name] = 0
            self.buffers[name] = ""

    def write_event(
        self,
        service: str,
        message: str,
        level: str = "INFO",
    ) -> None:
        """Write a formatted and colored log entry."""

        timestamp = datetime.now().strftime("%H:%M:%S")

        level = level.upper()
        level_style = self.LEVEL_STYLES.get(level, "white")

        log_line = Text()

        log_line.append(
            f"[{timestamp}] ",
            style="dim",
        )

        log_line.append(
            f"[{level}] ",
            style=level_style,
        )

        log_line.append(
            f"[{service.upper()}] ",
            style=self.SERVICE_STYLE,
        )

        log_line.append(
            message,
            style=level_style,
        )

        self.query_one("#server-log", RichLog).write(log_line)

    def read_logs(self) -> None:
        """Read new content from all service log files."""

        for service, path in self.log_files.items():
            if not path.is_file():
                continue

            try:
                size = path.stat().st_size
                offset = self.offsets.get(service, 0)

                if size < offset:
                    offset = 0
                    self.buffers[service] = ""

                if size == offset:
                    continue

                with path.open("rb") as file:
                    file.seek(offset)
                    content = file.read()
                    self.offsets[service] = file.tell()

                text = self.buffers.get(service, "")
                text += content.decode("utf-8", errors="replace")

                lines = text.split("\n")
                self.buffers[service] = lines.pop()

                for line in lines:
                    line = line.rstrip("\r")

                    if line:
                        self.write_event(
                            service,
                            line,
                            "SERVER",
                        )

            except OSError as error:
                self.write_event(
                    service,
                    str(error),
                    "ERROR",
                )
