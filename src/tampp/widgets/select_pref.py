from __future__ import annotations

from typing import Any

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Label, Static

from tampp.models import SelectOptions
from tampp.widgets.prefs_item import PrefsItem
from tampp.modals import SelectModal


class SelectPref(PrefsItem):
    """Preference widget for selecting a value from options."""

    DEFAULT_CLASSES = "select-pref"
    HAS_ARROW = True

    def __init__(
        self,
        key: str,
        label: str = "",
        description: str = "",
        *,
        options: SelectOptions,
        **kwargs: Any,
    ) -> None:
        self.options = options
        super().__init__(key, label, description, **kwargs)

    def get_value_label(self) -> str:
        return self.get_display_value()

    def get_display_value(self) -> str:
        for label, value in self.options:
            if value == self.current_value:
                return label

        return "None"

    def on_click(self, event) -> None:
        if self.on_click_callback is not None:
            self.on_click_callback(self)
            return
        SelectModal.open(
            self.app,
            options=self.options,
            title=self.setting_label,
            value=self.current_value,
            callback=self.handle_select_result,
        )

    def handle_select_result(self, value: Any | None) -> None:
        if value is not None:
            self.save_value(value)
