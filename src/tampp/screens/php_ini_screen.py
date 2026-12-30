from __future__ import annotations

from pathlib import Path

from textual import work
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import (
    Footer,
    Header,
    Input,
    Label,
    ListItem,
    ListView,
)

from tampp.core import Collection


class PhpIniScreen(Screen):
    """Display and search PHP INI configuration."""

    BINDINGS = [
        ("escape", "app.pop_screen", "Close"),
    ]

    def __init__(self, **kwargs) -> None:
        kwargs.setdefault("id", "php-ini-screen")
        super().__init__(**kwargs)

        self._ini_items: list[tuple[str, str]] = []

    def compose(self) -> ComposeResult:
        yield Header()

        with Vertical(id="php-ini-container"):
            yield Label(
                "Configuration File",
                classes="section-label",
            )

            with Horizontal(id="ini-path-row"):
                yield Label(
                    "php.ini",
                    id="ini-path-label",
                )

                yield Input(
                    placeholder="PHP configuration file path",
                    id="ini-path",
                    disabled=True,
                )

            yield Label(
                "Loading PHP configuration...",
                id="php-ini-info",
            )

            yield Input(
                placeholder="Search PHP INI directives...",
                id="ini-search",
            )

            yield ListView(id="php-ini-list")

        yield Footer()

    def on_mount(self) -> None:
        """Load PHP INI configuration."""
        self.load_ini()

    @work(thread=True)
    def load_ini(self) -> None:
        """Load PHP INI directives in a background thread."""

        try:
            ini_path = self.app.php.ini_path
            collection = self.app.php.ini_all

            self.app.call_from_thread(
                self.populate_list,
                ini_path,
                collection,
            )

        except Exception as error:
            self.app.call_from_thread(
                self.show_error,
                str(error),
            )

    def populate_list(
        self,
        ini_path: Path | None,
        collection: Collection,
    ) -> None:
        """Store and display PHP INI directives."""

        path_input = self.query_one("#ini-path", Input)

        path_input.value = (
            str(ini_path) if ini_path else "(No configuration file loaded)"
        )

        self._ini_items = [
            (str(name), self.format_value(value)) for name, value in collection.items()
        ]

        self.update_list()

    def update_list(self, query: str = "") -> None:
        """Filter and display PHP INI directives."""

        list_view = self.query_one("#php-ini-list", ListView)
        info = self.query_one("#php-ini-info", Label)

        list_view.clear()

        query = query.strip().casefold()

        filtered_items = [
            (name, value)
            for name, value in self._ini_items
            if query in name.casefold() or query in value.casefold()
        ]

        for name, value in filtered_items:
            row = Horizontal(
                Label(
                    name,
                    classes="ini-name",
                ),
                Input(
                    value=value,
                    disabled=True,
                    classes="ini-value",
                ),
                classes="ini-row",
            )

            list_view.append(ListItem(row))

        info.update(
            f"Showing {len(filtered_items)} of {len(self._ini_items)} directives"
        )

        if not filtered_items:
            list_view.append(
                ListItem(
                    Label(
                        "No matching directives found.",
                        classes="empty-message",
                    )
                )
            )

    def on_input_changed(self, event: Input.Changed) -> None:
        """Filter directives when the search input changes."""

        if event.input.id == "ini-search":
            self.update_list(event.value)

    def show_error(self, message: str) -> None:
        """Display configuration loading errors."""

        self.query_one("#php-ini-info", Label).update(
            "Unable to load PHP configuration."
        )

        list_view = self.query_one("#php-ini-list", ListView)
        list_view.clear()

        list_view.append(
            ListItem(
                Label(
                    message,
                    classes="empty-message",
                )
            )
        )

    @staticmethod
    def format_value(value) -> str:
        """Format PHP INI values for display."""

        if value is None:
            return "None"

        if isinstance(value, bool):
            return "On" if value else "Off"

        if value == "":
            return "(empty)"

        return str(value)
