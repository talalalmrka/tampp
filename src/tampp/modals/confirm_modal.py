from __future__ import annotations

from collections.abc import Callable
from typing import Any

from textual.app import App
from textual.containers import Vertical, Horizontal
from textual.widgets import Button, Label

from tampp.modals.modal import Modal, ModalDialog


ConfirmCallback = Callable[[bool | None], Any]


class ConfirmModal(Modal[ConfirmCallback]):
    """Reusable confirmation modal."""

    def __init__(
        self,
        message: str,
        confirm_label: str = "Confirm",
        cancel_label: str = "Cancel",
        **kwargs,
    ) -> None:
        kwargs.setdefault("title", "Confirm action")
        super().__init__(**kwargs)
        self.message = message
        self.confirm_label = confirm_label
        self.cancel_label = cancel_label

    @classmethod
    def open(
        cls,
        app: App,
        message: str,
        confirm_label: str = "Confirm",
        cancel_label: str = "Cancel",
        *,
        callback: ConfirmCallback | None = None,
        **kwargs: Any,
    ) -> None:
        """Open the directory browser screen."""

        app.push_screen(
            cls(
                message=message,
                confirm_label=confirm_label,
                cancel_label=cancel_label,
                **kwargs,
            ),
            callback=callback,
        )

    def compose(self):
        with ModalDialog():
            with Vertical(classes="modal-body"):
                yield Label(
                    str(self.message),
                    id="confirm-message",
                    classes="confirm-message",
                )

            with Horizontal(
                id="modal-footer",
                classes="modal-footer",
            ):
                yield Button(self.confirm_label, id="confirm", classes="mr-1")

                yield Button(
                    self.cancel_label,
                    id="cancel",
                    variant="error",
                )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "confirm":
            self.dismiss(True)

        elif event.button.id == "cancel":
            self.dismiss(False)


def confirm(
    app: App,
    message: str,
    confirm_label: str = "Confirm",
    cancel_label: str = "Cancel",
    *,
    callback: ConfirmCallback | None = None,
    **kwargs: Any,
) -> None:
    """Open a confirmation modal."""
    ConfirmModal.open(
        app=app,
        message=message,
        confirm_label=confirm_label,
        cancel_label=cancel_label,
        callback=callback,
        **kwargs,
    )
