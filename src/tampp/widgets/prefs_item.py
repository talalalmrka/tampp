from __future__ import annotations

from typing import Any

from textual.message import Message
from textual.widgets import Static, Switch

from tampp.config import settings
from tampp.widgets.list_group_item import ListGroupItem, ListGroupItemVariant


class PrefsItem(ListGroupItem):
    """Base widget for application preferences."""

    DEFAULT_CLASSES = "prefs-item"

    class Changed(Message):
        """Posted when the current directory changes."""

        def __init__(
            self,
            key: str = "",
            value: Any = None,
        ) -> None:
            self.key = key
            self.value = value
            super().__init__()

    def __init__(
        self,
        key: str = "",
        label: str | None = None,
        description: str | None = None,
        info: str | None = None,
        start: Iterable[Widget] | None = None,
        end: Iterable[Widget] | None = None,
        value: Any = None,
        *,
        variant: ListGroupItemVariant = "normal",
        on_click=None,
        **kwargs: Any,
    ) -> None:
        self.setting_key = key
        self.setting_label = label
        self.description = description

        self.current_value = settings.get(key) if key else value

        self.custom_value = str(value) if value is not None else ""

        super().__init__(
            label=label,
            description=self.get_value_label(),
            info=info,
            start=start,
            end=end,
            variant=variant,
            on_click=on_click,
            classes=self.DEFAULT_CLASSES,
            **kwargs,
        )

    def get_value_label(self) -> str:
        """Return the text representation of the current value."""
        if not self.setting_key:
            return self.custom_value

        if self.current_value is None:
            return ""

        return str(self.current_value)

    def save_value(self, value: Any) -> None:
        """Save a preference value."""
        if not self.setting_key:
            self.custom_value = str(value)
            self.update_value()
            return

        settings.update(self.setting_key, value)

        self.current_value = value
        self.update_value()
        self.post_message(self.Changed(self.setting_key, self.current_value))

    def reload_value(self) -> None:
        """Reload the preference value from settings."""
        if not self.setting_key:
            return

        self.current_value = settings.get(self.setting_key)
        self.update_value()

    def set_value(self, value: Any) -> None:
        """Set a custom displayed value."""
        self.custom_value = str(value)
        self.update_value()

    def update_value(self) -> None:
        """Update the preference widget display."""
        value = self.get_value_label()

        try:
            self.query_one("#item-description", Static).update(value)
        except Exception:
            pass

    def notify_invalid(self, message: str) -> None:
        """Display an error notification."""
        self.notify(message, severity="error")
