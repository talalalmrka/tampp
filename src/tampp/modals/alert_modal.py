from __future__ import annotations

from typing import Literal, Sequence, Union
from textual import on
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widget import Widget
from textual.widgets import Button, Label, Static

from tampp.modals.modal import Modal, ModalDialog


AlertVariant = Literal["normal", "info", "success", "warning", "error"]
AlertItem = Union[str, Widget]
AlertContent = Union[AlertItem, Sequence[AlertItem]]


class AlertModal(Modal):
    """Display an alert with text, widgets, or mixed content."""

    VARIANTS = {
        "normal": {
            "icon": "NORMAL",
            "title": "Alert",
        },
        "info": {
            "icon": "INFO",
            "title": "Information",
        },
        "success": {
            "icon": "SUCCESS",
            "title": "Success",
        },
        "warning": {
            "icon": "WARNING",
            "title": "Warning",
        },
        "error": {
            "icon": "ERROR",
            "title": "Error",
        },
    }

    def __init__(
        self,
        message: AlertContent,
        title: str | None = None,
        variant: AlertVariant = "normal",
        button_label: str = "OK",
        dismissable: bool = True,
    ) -> None:
        if variant not in self.VARIANTS:
            raise ValueError(f"Unsupported alert variant: {variant}")

        if isinstance(message, (str, Widget)):
            self.message: list[AlertItem] = [message]
        else:
            self.message = list(message)

        self.variant = variant
        self.button_label = button_label

        config = self.VARIANTS[variant]

        super().__init__(
            title=title or config["title"],
            dismissable=dismissable,
            classes=f"modal-overlay alert-modal {variant}",
        )

    @classmethod
    def show(
        cls,
        app: App,
        message: AlertContent,
        *,
        variant: AlertVariant = "normal",
        title: str | None = None,
        button_label: str = "OK",
        dismissable: bool = True,
    ):
        """Display an alert using the specified application."""

        return app.push_screen(
            cls(
                message=message,
                title=title,
                variant=variant,
                button_label=button_label,
                dismissable=dismissable,
            )
        )

    def compose(self) -> ComposeResult:
        with ModalDialog():
            with Vertical(classes="modal-body"):
                for item in self.message:
                    if isinstance(item, str):
                        yield Static(item, classes="alert-message")
                    elif isinstance(item, Widget):
                        yield item
                    else:
                        raise TypeError(
                            f"Unsupported alert content: {type(item).__name__}"
                        )

            with Horizontal(classes="modal-footer"):
                yield Button(
                    self.button_label,
                    variant="primary",
                    id="alert-confirm",
                )

    @on(Button.Pressed, "#alert-confirm")
    def on_button_pressed(self) -> None:
        self.dismiss()


def alert(
    app: App,
    message: AlertContent,
    *,
    variant: AlertVariant = "normal",
    title: str | None = None,
    button_label: str = "OK",
    dismissable: bool = True,
):
    """Quickly display an alert."""

    return AlertModal.show(
        app,
        message,
        variant=variant,
        title=title,
        button_label=button_label,
        dismissable=dismissable,
    )
