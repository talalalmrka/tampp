from __future__ import annotations

from textual.containers import Vertical, Horizontal
from textual.widgets import Label, Static, Switch

from tampp.widgets.prefs_item import PrefsItem


class SwitchPref(PrefsItem):
    """Preference widget for boolean settings."""

    DEFAULT_CLASSES = "switch-pref"

    def compose_start(self):
        with Vertical(classes="item-switch-container"):
            yield Switch(
                value=bool(self.current_value),
                id="item-switch",
                classes="item-switch",
            )

    def composee(self):
        with Vertical(classes="prefs-item-switch-container"):
            yield Switch(
                value=bool(self.current_value),
                id="prefs-item-switch",
                classes="prefs-item-switch",
            )

        with Vertical(classes="prefs-item-content"):
            yield Label(
                self.setting_label,
                classes="prefs-item-label",
            )

            if self.description:
                yield Label(
                    self.description,
                    classes="prefs-item-description",
                )

            yield Static(
                # str(self.current_value if self.current_value is not None else ""),
                "--",
                id="prefs-item-value",
                classes="prefs-item-value",
            )

    def on_click(self, event) -> None:
        if self.on_click_callback is not None:
            self.on_click_callback(self)
            return
        try:
            switch = self.query_one("#item-switch", Switch)
            switch.toggle()
        except Exception:
            pass

    def on_switch_changed(self, event: Switch.Changed) -> None:
        if not event.switch.has_class("item-switch"):
            return

        self.save_value(event.value)
