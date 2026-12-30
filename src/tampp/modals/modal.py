from __future__ import annotations

from textual.containers import Vertical
from textual.events import Click
from textual.screen import ModalScreen, ScreenResultType


class ModalDialog(Vertical):
    """A reusable modal dialog container."""

    DEFAULT_CLASSES = "modal-dialog"

    def __init__(
        self,
        title: str | None = None,
        subtitle: str | None = None,
        **kwargs,
    ):
        super().__init__(**kwargs)

        self.border_title = title
        self.border_subtitle = subtitle


class Modal(ModalScreen[ScreenResultType]):
    """A reusable modal screen with configurable dismissal behavior."""

    DEFAULT_CLASSES = "modal-overlay"

    def __init__(
        self,
        title: str | None = None,
        subtitle: str | None = None,
        dismissable: bool = True,
        **kwargs,
    ):
        super().__init__(**kwargs)

        self.title = title
        self.subtitle = subtitle
        self.dismissable = dismissable

    def on_mount(self) -> None:
        self.mount_titles()

    def mount_titles(self) -> None:
        try:
            dialog = self.query_one(ModalDialog)
            dialog.border_title = self.title
            dialog.border_subtitle = self.subtitle
        except Exception:
            pass

    def on_click(self, event: Click) -> None:
        if self.dismissable and event.widget is self:
            self.dismiss()
