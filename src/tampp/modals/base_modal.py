from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.events import Click
from textual.screen import ModalScreen
from textual.widget import Widget
from textual.widgets import Label


class ModalOverlay(Vertical):
    DEFAULT_CLASSES = "modal-overlay"
    """Overlay widget that dismisses its modal when clicked."""

    def on_click(self, event: Click) -> None:
        if event.widget is self:
            self.screen.dismiss()


class BaseModal(ModalScreen[Any]):
    """Reusable modal with title, content, and footer regions."""

    DEFAULT_CLASSES = "modal"
    DEFAULT_CSSC = """
    BaseModal {
        background: transparent;
    }

    ModalOverlay {
        width: 100%;
        height: 100%;
        align: center middle;
        background: $background 60%;
    }

    #modal-dialog {
        width: 70;
        max-width: 90%;
        height: auto;
        max-height: 90%;
        background: $surface;
        border: round $primary;
        padding: 1 2;
    }

    #modal-header {
        height: auto;
        padding-bottom: 1;
        border-bottom: solid $border;
    }

    #modal-title {
        width: 1fr;
        text-style: bold;
        color: $text;
    }

    #modal-content {
        height: auto;
        max-height: 1fr;
        padding: 1 0;
        overflow-y: auto;
    }

    #modal-footer {
        height: auto;
        min-height: 1;
        padding-top: 1;
        border-top: solid $border;
        align: right middle;
    }
    """

    def __init__(
        self,
        title: str | None = None,
        content: Iterable[Widget] | None = None,
        footer: Iterable[Widget] | None = None,
        *,
        id: str | None = None,
        classes: str | None = None,
    ) -> None:
        super().__init__(id=id, classes=classes)

        self.title = title
        self._content = tuple(content or ())
        self._footer = tuple(footer or ())

    def on_mount(self) -> None:
        try:
            self.query_one("#modal-dialog", Vertical).border_title = self.title
        except Exception:
            pass

    def compose(self) -> ComposeResult:
        with ModalOverlay(id="modal-overlay"):
            with Vertical(id="modal-dialog"):
                # if self.title:
                #     with Horizontal(id="modal-header"):
                #         yield Label(self.title, id="modal-title")

                with Vertical(id="modal-content"):
                    yield from self.compose_content()

                with Horizontal(id="modal-footer"):
                    yield from self.compose_footer()

    def compose_content(self) -> ComposeResult:
        """Compose the main content region."""
        yield from self._content

    def compose_footer(self) -> ComposeResult:
        """Compose the footer region."""
        yield from self._footer
