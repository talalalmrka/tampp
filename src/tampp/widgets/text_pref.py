from __future__ import annotations

from textual.containers import Vertical
from textual.widgets import Label, Static

# from tampp.screens import SettingsEditScreen
from tampp.modals import TextModal
from tampp.widgets.prefs_item import PrefsItem


class TextPref(PrefsItem):
    """Preference widget for editable text and numeric values."""

    DEFAULT_CLASSES = "text-pref"
    HAS_ARROW = True

    def on_click(self, event) -> None:
        if self.on_click_callback is not None:
            self.on_click_callback(self)
            return

        TextModal.open(
            self.app,
            title=self.setting_label,
            value=self.current_value,
            callback=self.handle_edit_result,
        )
        # self.app.push_screen(
        #     TextModal(
        #         self.setting_label,
        #         str(self.current_value if self.current_value is not None else ""),
        #     ),
        #     self.handle_edit_result,
        # )

    def handle_edit_result(self, value: str | None) -> None:
        if value is None:
            return

        original_value = self.current_value

        try:
            if isinstance(original_value, int) and not isinstance(original_value, bool):
                value = int(value)
            elif isinstance(original_value, float):
                value = float(value)

        except ValueError:
            self.notify_invalid("Invalid value.")
            return

        self.save_value(value)
