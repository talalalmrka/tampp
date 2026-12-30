from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, Container
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Input, Label

from tampp.widgets.fg_directory_tree import FgDirectoryTree
from tampp.utils import copy_to_clipboard


class DirectoryTreeScreen(Screen):
    """A reusable directory browser screen."""

    TITLE = "Directory"
    DEFAULT_CLASSES = "directory-tree-screen"

    BINDINGS = [
        Binding("escape", "close", "Close", priority=True),
    ]

    DEFAULT_CSS = """
    DirectoryTreeScreen {
        layout: vertical;
    }

    .wrapper {
        width: 100%;
        height: 100%;
        padding: 1;
    }

    #path-container {
        layout: horizontal;
        width: 100%;
        height: auto;
        margin: 1 0 0 0;
    }

    #path-input {
        width: 1fr;
    }

    #path-input.-invalid {
        border: tall $error;
    }

    #copy-path {
        width: 5;
        min-width: 5;
        margin-left: 1;
    }

    #directory-error {
        width: 100%;
        height: auto;
        color: $error;
        padding: 0 1;
    }

    #directory-tree {
        height: 1fr;
    }

    #actions-container {
        layout: grid;
        width: 100%;
        height: auto;
        grid-size: 2;
        grid-columns: 1fr auto;
        margin: 1 0;
        content-align: center middle;
    }
    """

    def __init__(
        self,
        path: str | Path,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)

        self.path = Path(path).expanduser().resolve()
        self.title = str(self.path)

    @classmethod
    def open(
        cls,
        app: App,
        path: str | Path,
        *,
        callback: Callable[[Path | None], Any] | None = None,
        **kwargs: Any,
    ) -> None:
        """Open the directory browser screen."""

        app.push_screen(
            cls(path, **kwargs),
            callback=callback,
        )

    def compose(self) -> ComposeResult:
        yield Header()

        with Vertical(classes="wrapper"):
            with Horizontal(id="path-container"):
                yield Input(
                    value=str(self.path),
                    placeholder="Enter directory path...",
                    id="path-input",
                )

                yield Button(
                    "📋",
                    id="copy-path",
                    variant="primary",
                )

            yield Label(
                "",
                id="directory-error",
            )

            yield FgDirectoryTree(
                self.path,
                id="directory-tree",
            )

            with Container(id="actions-container"):
                yield Button(
                    "Close",
                    id="close",
                    variant="error",
                )

        yield Footer()

    def on_mount(self) -> None:
        """Validate the initial directory."""

        if not self.path.is_dir():
            self._show_path_error(f"Directory does not exist: {self.path}")

    def on_input_changed(
        self,
        event: Input.Changed,
    ) -> None:
        """Validate the entered path and update the directory tree."""

        if event.input.id != "path-input":
            return

        raw_path = event.value.strip()

        if not raw_path:
            self._show_path_error("Please enter a directory path.")
            return

        try:
            new_path = Path(raw_path).expanduser().resolve()
        except (OSError, RuntimeError, ValueError):
            self._show_path_error("Invalid directory path.")
            return

        if not new_path.is_dir():
            self._show_path_error(f"Directory does not exist: {new_path}")
            return

        self._clear_path_error()

        if new_path == self.path:
            return

        tree = self.query_one(
            "#directory-tree",
            FgDirectoryTree,
        )

        tree.path = new_path

    def _show_path_error(self, message: str) -> None:
        """Display a path validation error."""

        self.query_one(
            "#path-input",
            Input,
        ).add_class("-invalid")

        self.query_one(
            "#directory-error",
            Label,
        ).update(message)

    def _clear_path_error(self) -> None:
        """Clear path validation errors."""

        self.query_one(
            "#path-input",
            Input,
        ).remove_class("-invalid")

        self.query_one(
            "#directory-error",
            Label,
        ).update("")

    def on_directory_tree_file_selected(
        self,
        event: FgDirectoryTree.FileSelected,
    ) -> None:
        """Handle file selection."""

        self.app.notify(f"File selected: {event.path}")

    def on_fg_directory_tree_path_changed(
        self,
        event: FgDirectoryTree.PathChanged,
    ) -> None:
        """Handle current directory changes."""

        self.path = event.path
        self.title = str(self.path)

        path_input = self.query_one(
            "#path-input",
            Input,
        )

        if path_input.value != str(self.path):
            path_input.value = str(self.path)

        self._clear_path_error()

    def on_button_pressed(
        self,
        event: Button.Pressed,
    ) -> None:
        """Handle toolbar buttons."""

        if event.button.id == "close":
            self.action_close()

        elif event.button.id == "copy-path":
            copy_to_clipboard(str(self.path))

            self.app.notify(
                "Path copied to clipboard.",
                severity="information",
            )

    def action_close(self) -> None:
        """Close the directory browser."""

        self.app.pop_screen()


def dir_screen(
    app: App,
    path: str | Path,
    *,
    callback: Callable[[Path | None], Any] | None = None,
    **kwargs: Any,
) -> None:
    """Open the directory browser."""

    DirectoryTreeScreen.open(
        app,
        path,
        callback=callback,
        **kwargs,
    )
