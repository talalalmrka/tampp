from pathlib import Path
from textual import log
from textual.app import ComposeResult
from textual.widgets import TabPane, Label, DirectoryTree

from tampp.modals import DebugDumpModal
from tampp.widgets import BaseTabPane, FgDirectoryTree


class TabDirTree(BaseTabPane):
    def __init__(self, **kwargs):
        self.path = Path("/shared/tampp").expanduser().resolve()
        super().__init__(**kwargs)

    def compose(self) -> ComposeResult:
        yield Label(
            str(self.path),
            id="current-path",
        )
        yield FgDirectoryTree(self.path)

    def on_fg_directory_tree_path_changed(
        self,
        event: FgDirectoryTree.PathChanged,
    ) -> None:
        """Handle current directory changes."""
        self.path = event.path
        self.title = str(self.path)

        self.query_one("#current-path", Label).update(str(self.path))

    def on_directory_tree_file_selected(
        self,
        event: DirectoryTree.FileSelected,
    ) -> None:
        self.notify(f"Node: {event.path}")
        DebugDumpModal.open(
            event,
            app=self.app,
            title="File selected",
        )
