from __future__ import annotations

import json
from io import StringIO
from typing import Any

from rich.console import Console, RenderableType
from rich.panel import Panel
from rich.pretty import Pretty
from rich.syntax import Syntax
from rich.text import Text

from textual import on
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Label, RichLog


class DebugDumpModal(ModalScreen[None]):
    """A reusable debug dump modal with rich formatting."""

    DEFAULT_CLASSES = "modal-overlay"
    BINDINGS = [
        ("escape", "dismiss", "Close"),
    ]

    DEFAULT_CSSC = """
    DebugDumpScreen {
        align: center middle;
        background: $background 60%;
    }

    #debug-dump-dialog {
        width: 90%;
        height: 85%;
        max-width: 120;
        border: round $primary;
        background: $surface;
        padding: 1;
    }

    #debug-dump-header {
        height: 3;
        align: center middle;
        border-bottom: solid $primary-darken-2;
        margin-bottom: 1;
    }

    #debug-dump-title {
        width: 1fr;
        content-align: left middle;
        text-style: bold;
        color: $text;
    }

    #debug-dump-content {
        height: 1fr;
        border: round $surface-lighten-2;
        background: $surface-darken-1;
        padding: 1;
        scrollbar-size: 1 1;
    }

    #debug-dump-footer {
        height: 3;
        align: right middle;
        margin-top: 1;
    }

    #debug-dump-footer Button {
        min-width: 12;
        margin-left: 1;
    }
    """

    def __init__(
        self,
        *values: Any,
        title: str = "Debug Dump",
        subtitle: str | None = None,
        language: str | None = None,
    ) -> None:
        super().__init__()

        self.values = values
        self.title = title
        self.language = language
        self._plain_text = ""

    @classmethod
    def open(
        cls,
        app: App,
        *values: Any,
        title: str = "Debug Dump",
        subtitle: str | None = None,
        language: str | None = None,
    ) -> None:
        """Open a debug dump modal from any running Textual app."""

        app.push_screen(
            cls(
                *values,
                title=title,
                subtitle=subtitle,
                language=language,
            ),
        )

    def compose(self) -> ComposeResult:
        with Vertical(
            id="modal-dialog",
            classes="modal-dialog",
        ):
            with Vertical(
                id="modal-body",
                classes="modal-body",
            ):
                yield RichLog(
                    id="debug-dump-content",
                    classes="debug-dump-content",
                    wrap=True,
                    markup=False,
                    highlight=False,
                    auto_scroll=False,
                )

            with Horizontal(
                id="modal-footer",
                classes="modal-footer",
            ):
                yield Button(
                    "Copy",
                    id="copy",
                    variant="primary",
                )
                yield Button(
                    "Close",
                    id="close",
                    variant="default",
                )

    def on_mount(self) -> None:
        """Render all supplied values."""
        log = self.query_one("#debug-dump-content", RichLog)

        for index, value in enumerate(self.values, start=1):
            renderable = self._make_renderable(value)

            panel = Panel(
                renderable,
                title=f"Value {index}",
                title_align="left",
                border_style="cyan",
                padding=(1, 2),
                expand=True,
            )

            log.write(panel)

        self._plain_text = self._render_plain_text()

    def _make_renderable(self, value: Any) -> RenderableType:
        """Convert any Python value into a Rich renderable."""

        if isinstance(value, str):
            return self._make_string_renderable(value)

        return Pretty(
            value,
            expand_all=True,
            indent_guides=True,
            overflow="fold",
        )

    def _make_string_renderable(self, value: str) -> RenderableType:
        """Detect JSON or render text with optional syntax highlighting."""

        language = self.language

        if language is None:
            try:
                json_value = json.loads(value)
            except (json.JSONDecodeError, ValueError):
                return Text(value)

            formatted = json.dumps(
                json_value,
                indent=4,
                ensure_ascii=False,
            )

            return Syntax(
                formatted,
                "json",
                theme="monokai",
                line_numbers=True,
                word_wrap=True,
            )

        if language.lower() in {"text", "plain", "plaintext"}:
            return Text(value)

        return Syntax(
            value,
            language,
            theme="monokai",
            line_numbers=True,
            word_wrap=True,
        )

    def _render_plain_text(self) -> str:
        """Generate a copyable text representation."""

        output = StringIO()

        console = Console(
            file=output,
            force_terminal=False,
            color_system=None,
            width=100,
        )

        for index, value in enumerate(self.values, start=1):
            console.print(f"Value {index}")
            console.print(
                value
                if isinstance(value, str)
                else Pretty(
                    value,
                    expand_all=True,
                    indent_guides=True,
                    overflow="fold",
                )
            )
            console.print()

        return output.getvalue()

    @on(Button.Pressed, "#close")
    def close_modal(self) -> None:
        self.dismiss()

    @on(Button.Pressed, "#copy")
    def copy_dump(self) -> None:
        self.app.copy_to_clipboard(self._plain_text)
        self.notify(
            "Debug dump copied to clipboard.",
            title="Debug",
            severity="information",
        )

    def action_dismiss(self) -> None:
        self.dismiss()


def dd(
    *values: Any,
    app: App,
    title: str = "Debug Dump",
    subtitle: str | None = None,
    language: str | None = None,
) -> None:
    """Open a debug dump modal from any running Textual app."""

    DebugDumpModal.open(
        *values,
        app=app,
        title=title,
        subtitle=subtitle,
        language=language,
    )
