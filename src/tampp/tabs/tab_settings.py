from pathlib import Path

from rich.pretty import Pretty
from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Static, TabPane
from textual_fspicker import Filters

from tampp.config import settings

# from tampp.containers import Card
from tampp.modals import confirm, DebugDumpModal
from tampp.screens import CodeEditorScreen
from tampp.widgets import (
    BaseTabPane,
    Card,
    PrefsGroup,
    PrefsItem,
    SelectPref,
    SwitchPref,
    TextPref,
    PathPref,
)


class TabSettings(BaseTabPane):
    """Application settings tab."""

    def __init__(self, **kwargs):
        kwargs.setdefault("id", "settings")
        title = kwargs.pop("title", "Settings")

        super().__init__(title, **kwargs)

    def compose(self) -> ComposeResult:
        with VerticalScroll():
            with PrefsGroup("General"):
                yield SelectPref(
                    "general.theme",
                    label="Theme",
                    description="Application theme.",
                    options=[
                        ("Textual Dark", "textual-dark"),
                        ("Textual Light", "textual-light"),
                        ("Ansi Dark", "ansi-dark"),
                        ("Ansi Light", "ansi-light"),
                        ("Atom One Dark", "atom-one-dark"),
                        ("Atom one Light", "atom-one-light"),
                        ("Dracula", "dracula"),
                        ("Monokai", "monokai"),
                        ("Nord", "nord"),
                        ("Tokyo night", "tokyo-night"),
                    ],
                )

                yield SwitchPref(
                    "general.confirm_before_stop",
                    "Confirm before stop",
                )

                yield SwitchPref(
                    "general.show_notifications",
                    "Notifications",
                )

                yield SelectPref(
                    "general.startup_tab",
                    label="Startup Tab",
                    description="Application startup tab.",
                    options=self.app.select_options,
                )

            with PrefsGroup("PHP Server"):
                yield TextPref(
                    "php.host",
                    label="Host",
                    description="PHP server host.",
                )

                yield TextPref(
                    "php.port",
                    label="Port",
                    description="PHP server port.",
                )

                yield PathPref(
                    "php.document_root",
                    label="Document Root",
                    description="The document root of PHP server.",
                    type="dir",
                    options=PathPref.PickerOptions(
                        title="Select document root",
                    ),
                )

                yield PathPref(
                    "php.dashboard_path",
                    label="Dashboard Path",
                    description="The dashboard directory of PHP server.",
                    type="dir",
                    options=PathPref.PickerOptions(
                        title="Select dashboard directory",
                    ),
                )

                yield PathPref(
                    "php.ini",
                    label="Config (php.ini)",
                    description="PHP configuration file.",
                    type="file",
                    options=PathPref.PickerOptions(
                        title="Select PHP configuration file",
                        extensions=("ini"),
                    ),
                )

                yield PathPref(
                    "php.router",
                    label="Router",
                    description="PHP server router script.",
                    type="file",
                    options=PathPref.PickerOptions(
                        title="Select router script",
                        extensions=(
                            "php",
                            "phtml",
                        ),
                    ),
                )

                yield SwitchPref(
                    "php.auto_start",
                    "Auto Start",
                    "Start PHP server on application startup.",
                )

            with PrefsGroup("MariaDB"):
                yield TextPref(
                    "mariadb.host",
                    label="Host",
                )

                yield TextPref(
                    "mariadb.port",
                    label="Port",
                )

                yield SwitchPref(
                    "mariadb.auto_start",
                    "Auto Start",
                    "Start MariaDB server on application startup.",
                )

            with PrefsGroup("Others"):
                yield PrefsItem(
                    label="Edit (settings.json)",
                    description=self._display(settings.settings_file),
                    on_click=self.edit_file,
                )

                yield PrefsItem(
                    label="Reset settings",
                    description="Reset settings to defaults.",
                    variant="error",
                    on_click=self.reset_settings,
                )

            with Card("Current settings"):
                yield Static(
                    Pretty(settings.to_dict()),
                    id="settings-preview",
                )

            with Card("Default settings", classes="card mt-1"):
                yield Static(
                    Pretty(settings.defaults),
                    id="settings-defaults",
                )

    def refresh_prefs(self) -> None:
        """Reload all preference widgets and refresh the preview."""

        for pref in self.query(PrefsItem):
            pref.reload_value()

        self.query_one("#settings-preview", Static).update(Pretty(settings.to_dict()))

        self.query_one("#settings-defaults", Static).update(Pretty(settings._defaults))

    # def reset_settings(self, pref: PrefsItem) -> None:
    #     """Restore default settings."""

    #     settings.reset(save=True)
    #     self.refresh_prefs()

    #     self.notify("Settings restored to defaults.")

    def edit_settings(self, pref: PrefsItem) -> None:
        """Open the settings file editor."""

        self.app.push_screen(CodeEditorScreen(SETTINGS_FILE))

    def reset_settings(self, pref: PrefsItem) -> None:
        """Ask for confirmation before restoring default settings."""
        confirm(
            self.app,
            title="Reset Settings",
            message=(
                "Are you sure you want to reset all settings "
                "to their default values?\n\n"
                "This action cannot be undone."
            ),
            confirm_label="Reset",
            cancel_label="Cancel",
            callback=lambda result: self.apply_settings_reset()
            if result is True
            else None,
        )

    def apply_settings_reset(self) -> None:
        """Restore default settings and refresh the UI."""
        settings.reset(save=True)
        self.refresh_prefs()
        self.notify("Settings restored to defaults.", severity="success")

    def on_prefs_item_changed(self, event: PrefsItem.Changed):
        # DebugDumpModal.open(app=self.app, event)
        self.app.notify(f"Setting changed: {event.key}: {event.value}")
        if event.key == "general.theme":
            self.app.theme = event.value
            return
