from __future__ import annotations

from pathlib import Path
from typing import Any

from textual import on
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.timer import Timer
from textual.widgets import Button, Footer, Header, Input, RichLog, Static

from tampp.utils import copy_to_clipboard


class LogScreen(Screen):
    """A reusable log file viewer screen."""

    TITLE = "Log viewer"
    DEFAULT_CLASSES = "screen"

    BINDINGS = [
        Binding("escape", "close", "Close", priority=True),
    ]

    COPY_ICON = "📋"
    COPIED_ICON = "✓"
    COPY_DURATION = 2.0

    def __init__(
        self,
        path: str | Path,
        highlight: bool = False,
        markup: bool = False,
        max_lines: int | None = 2000,
        min_width: int = 73,
        wrap: bool = False,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)

        self._path = Path(path).expanduser().resolve()
        self._highlight = highlight
        self._markup = markup
        self._max_lines = max_lines
        self._min_width = min_width
        self._wrap = wrap

        self._copy_timer: Timer | None = None

    @property
    def path(self) -> Path:
        """Return the current log file path."""
        return self._path

    @classmethod
    def open(
        cls,
        app: App,
        path: str | Path,
        highlight: bool = False,
        markup: bool = False,
        max_lines: int | None = 2000,
        min_width: int = 73,
        wrap: bool = False,
        **kwargs: Any,
    ) -> None:
        """Open the log viewer screen."""
        app.push_screen(
            cls(
                path=path,
                highlight=highlight,
                markup=markup,
                max_lines=max_lines,
                min_width=min_width,
                wrap=wrap,
                **kwargs,
            ),
        )

    def compose(self) -> ComposeResult:
        with Vertical(classes="h-auto dock-top"):
            yield Header()

            with Horizontal(classes="w-full h-auto mt-1"):
                yield Input(
                    value=str(self.path),
                    placeholder="Enter log path...",
                    id="path-input",
                    classes="w-1fr p-0 border-none",
                )

                yield Button(
                    self.COPY_ICON,
                    id="copy",
                    # variant="primary",
                    classes="p-0",
                )
        with Vertical(classes="h-1fr mt-1"):
            yield Static(
                "",
                id="log-error",
                classes="hidden h-auto",
                markup=False,
            )

            yield RichLog(
                id="log",
                highlight=self._highlight,
                markup=self._markup,
                max_lines=self._max_lines,
                min_width=self._min_width,
                wrap=self._wrap,
                classes="h-full",
            )

        with Vertical(classes="h-auto dock-bottom"):
            with Horizontal(classes="h-auto"):
                yield Button(
                    "Close",
                    id="close",
                    variant="error",
                )

            yield Footer()

    def on_mount(self) -> None:
        """Load the initial log file."""
        self.load_log()

    def load_log(self) -> None:
        """Load the current log file or display an error."""
        log = self.query_one("#log", RichLog)
        error = self.query_one("#log-error", Static)

        log.clear()

        try:
            if not self.path.is_file():
                self.show_error(f"Invalid log file path:\n{self.path}")
                return

            content = self.path.read_text(
                encoding="utf-8",
                errors="replace",
            )

        except (OSError, ValueError) as exc:
            self.show_error(f"Unable to read log file:\n{self.path}\n\n{exc}")
            return

        error.display = False
        log.display = True

        for line in content.splitlines():
            log.write(line)

    def show_error(self, message: str) -> None:
        """Hide the log and display an error message."""
        log = self.query_one("#log", RichLog)
        error = self.query_one("#log-error", Static)

        log.display = False
        error.update(message)
        error.display = True

    @on(Input.Submitted, "#path-input")
    def handle_path_submitted(self, event: Input.Submitted) -> None:
        """Load a new log file when Enter is pressed."""
        value = event.value.strip()

        if not value:
            self.show_error("Please enter a log file path.")
            return

        try:
            self._path = Path(value).expanduser().resolve()
        except (OSError, RuntimeError, ValueError) as exc:
            self.show_error(f"Invalid path:\n{exc}")
            return

        self.load_log()

    @on(Button.Pressed, "#copy")
    def handle_copy_pressed(self, event: Button.Pressed) -> None:
        """Copy the path and temporarily show a success icon."""
        button = event.button

        copy_to_clipboard(str(self.path))

        if self._copy_timer is not None:
            self._copy_timer.stop()

        button.label = self.COPIED_ICON
        button.variant = "success"

        self._copy_timer = self.set_timer(
            self.COPY_DURATION,
            self.reset_copy_button,
        )

        self.app.notify(
            "Path copied to clipboard.",
            severity="information",
        )

    def reset_copy_button(self) -> None:
        """Restore the original copy button appearance."""
        button = self.query_one("#copy", Button)

        button.label = self.COPY_ICON
        button.variant = "primary"

        self._copy_timer = None

    @on(Button.Pressed, "#close")
    def handle_close_pressed(self, event: Button.Pressed) -> None:
        self.action_close()

    def action_close(self) -> None:
        """Close the log viewer screen."""
        self.app.pop_screen()

    def on_unmount(self) -> None:
        """Stop the copy feedback timer."""
        if self._copy_timer is not None:
            self._copy_timer.stop()
            self._copy_timer = None


def show_log(
    app: App,
    path: str | Path,
    highlight: bool = False,
    markup: bool = False,
    max_lines: int | None = 2000,
    min_width: int = 73,
    wrap: bool = False,
    **kwargs: Any,
) -> None:
    """Open the log viewer screen."""
    LogScreen.open(
        app=app,
        path=path,
        highlight=highlight,
        markup=markup,
        max_lines=max_lines,
        min_width=min_width,
        wrap=wrap,
        **kwargs,
    )
