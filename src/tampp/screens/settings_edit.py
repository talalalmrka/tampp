from __future__ import annotations

from textual.containers import Vertical, Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label


class InputDialog(ModalScreen[str | None]):
    """Modal screen for editing a setting."""

    def __init__(
        self,
        label: str,
        value: str,
        **kwargs,
    ):
        self.setting_label = label
        self.setting_value = value

        super().__init__(**kwargs)

    def compose(self):
        with Vertical(id="dialog", classes="dialog"):
            yield Label(
                self.setting_label,
                id="dialog-title",
                classes="dialog-title",
            )

            yield Input(
                value=self.setting_value,
                id="dialog-input",
                classes="dialog-input",
            )

            with Horizontal(
                id="dialog-actions",
                classes="dialog-actions",
            ):
                yield Button(
                    "Save",
                    variant="primary",
                    id="dialog-save",
                    classes="dialog-save",
                )

                yield Button(
                    "Cancel",
                    id="dialog-cancel",
                    classes="dialog-cancel",
                )

    def on_mount(self) -> None:
        self.query_one("#dialog-input", Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "dialog-save":
            value = self.query_one("#dialog-input", Input).value
            self.dismiss(value)

        elif event.button.id == "cancel":
            self.dismiss(None)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "dialog-input":
            self.dismiss(event.value)
