from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from textual import work
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.events import Click
from textual.widgets import Label, Static
from textual_fspicker import FileOpen, SelectDirectory, Filters

from tampp.widgets.prefs_item import PrefsItem


PathType = Literal["file", "dir"]


@dataclass
class PickerOptions:
    """Configuration options for file and directory pickers."""

    location: str | Path | None = None
    title: str | None = None
    extensions: tuple[str, ...] = ()


class PathPref(PrefsItem):
    """Preference widget for selecting file or directory paths."""

    DEFAULT_CLASSES = "path-pref"
    HAS_ARROW = True

    PickerOptions = PickerOptions

    def __init__(
        self,
        key: str,
        label: str = "",
        description: str = "",
        type: PathType = "dir",
        *,
        options: PickerOptions | None = None,
        **kwargs: Any,
    ) -> None:
        if type not in ("file", "dir"):
            raise ValueError(f"Unsupported path type: {type}")

        self.type = type
        self.options = options or PickerOptions()

        super().__init__(
            key,
            label,
            description,
            **kwargs,
        )

    def composee(self) -> ComposeResult:
        """Compose the preference widget."""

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
                str(self.current_value or ""),
                id="prefs-item-value",
                classes="prefs-item-value",
            )

        with Vertical(classes="prefs-item-arrow-container"):
            yield Static(
                "❯",
                id="prefs-item-arrow",
                classes="prefs-item-arrow",
            )

    async def on_click(self, event: Click) -> None:
        """Handle preference click."""

        if self.on_click_callback is not None:
            self.on_click_callback(self)
            return

        self.select_path()

    def get_picker_location(self) -> Path:
        """Get the initial directory for the picker."""

        if self.options.location is not None:
            location = Path(self.options.location).expanduser()

        elif self.current_value:
            location = Path(str(self.current_value)).expanduser()

            if self.type == "file":
                location = location.parent

            elif location.is_file():
                location = location.parent

        else:
            location = Path.home()

        return self._get_existing_directory(location)

    @staticmethod
    def _get_existing_directory(location: Path) -> Path:
        """Find the nearest existing directory."""

        while not location.is_dir():
            parent = location.parent

            if parent == location:
                return Path.home()

            location = parent

        return location

    def get_filters(self) -> Filters | None:
        """Build file filters from supported extensions."""

        if self.type != "file" or not self.options.extensions:
            return None

        extensions = tuple(
            extension.lower().lstrip(".") for extension in self.options.extensions
        )

        return Filters(
            (
                "Supported files",
                lambda path: path.suffix.lower().lstrip(".") in extensions,
            )
        )

    @work
    async def select_path(self) -> None:
        """Open the appropriate path picker."""

        options = self.options

        location = self.get_picker_location()

        title = options.title or (
            "Select directory" if self.type == "dir" else "Select file"
        )

        if self.type == "dir":
            picker = SelectDirectory(
                location=location,
                title=title,
            )
        else:
            picker = FileOpen(
                location=location,
                title=title,
                filters=self.get_filters(),
            )

        selected = await self.app.push_screen_wait(picker)

        if selected is not None:
            self.handle_edit_result(str(selected))

    def handle_edit_result(self, value: str | None) -> None:
        """Save and update the selected path."""

        if value is None:
            return

        path = Path(value).expanduser()

        if self.type == "dir" and not path.is_dir():
            self.notify_invalid("Please select a valid directory.")
            return

        if self.type == "file" and not path.is_file():
            self.notify_invalid("Please select a valid file.")
            return

        value = str(path)

        self.save_value(value)

        self.query_one(
            "#prefs-item-value",
            Static,
        ).update(value)
