from __future__ import annotations

from textual.containers import Vertical, Horizontal, Container, Grid
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label

from tampp.modals.modal import Modal, ModalDialog


class TextModal(Modal[str | None]):
    """Modal screen for editing a setting."""

    DEFAULT_CLASSES = "modal-overlay"

    def __init__(
        self,
        value: str = "",
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.value = value

    @classmethod
    def open(
        cls,
        app: App,
        value: str = "",
        *,
        callback: Callable[[str | None], Any] | None = None,
        **kwargs: Any,
    ) -> None:
        """Open the directory browser screen."""

        app.push_screen(
            cls(
                value=value,
                **kwargs,
            ),
            callback=callback,
        )

    def compose(self):
        with ModalDialog():
            with Vertical(classes="modal-body"):
                yield Input(
                    value=str(self.value),
                    id="modal-input",
                    classes="modal-input",
                )

            with Horizontal(
                id="modal-footer",
                classes="modal-footer",
            ):
                yield Button(
                    "Save",
                    id="modal-save",
                    classes="modal-save",
                    variant="success",
                    # flat=True,
                )

                yield Button(
                    "Cancel",
                    id="modal-cancel",
                    classes="modal-cancel",
                    variant="warning",
                    # flat=True,
                )

    def on_mount(self) -> None:
        # super().on_mount()
        # self.query_one("#dialog", Vertical).border_title = self.setting_label
        self.query_one("#modal-input", Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "modal-save":
            value = self.query_one("#modal-input", Input).value
            self.dismiss(value)

        elif event.button.id == "modal-cancel":
            self.dismiss(None)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "modal-input":
            self.dismiss(event.value)
