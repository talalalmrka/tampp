from __future__ import annotations

from pathlib import Path
from rich.text import Text
from rich.style import Style
from textual.widgets._tree import TreeNode
from textual.types import DirEntry
from textual.widgets import DirectoryTree
from textual.message import Message


class FgDirectoryTree(DirectoryTree):
    """DirectoryTree with parent directory navigation."""

    # ICON_PARENT = "⤴️"
    ICON_PARENT = "↰"
    LABEL_PARENT = "Parent"

    class PathChanged(Message):
        """Posted when the current directory changes."""

        def __init__(self, path: Path) -> None:
            self.path = path
            super().__init__()

    def __init__(
        self,
        path: str | Path,
        *,
        name: str | None = None,
        id: str | None = None,
        classes: str | None = None,
        disabled: bool = False,
        show_root: bool = False,
        show_parent: bool = True,
    ) -> None:
        super().__init__(
            str(path),
            name=name,
            id=id,
            classes=classes,
            disabled=disabled,
        )

        self.show_root = show_root
        self.show_parent = show_parent

        self._parent_node = None

    async def on_mount(self) -> None:
        """Initialize the directory tree."""
        await self.reload()
        self._add_parent_item()

    async def watch_path(self) -> None:
        """Reload the tree whenever the current path changes."""
        await super().watch_path()
        self._add_parent_item()
        self.post_message(self.PathChanged(self.path))

    def _add_parent_item(self) -> None:
        """Insert the parent directory as the first tree item."""
        self._parent_node = None

        if not self.show_parent:
            return

        parent = self.path.parent

        if parent == self.path:
            return

        self._parent_node = self.root.add_leaf(
            self.LABEL_PARENT,
            data=DirEntry(parent, True),
            before=0,
        )
        self.refresh()

    def render_label(
        self,
        node: TreeNode[DirEntry],
        base_style: Style,
        style: Style,
    ) -> Text:
        """Render directory labels with a custom parent icon."""

        if (
            node.data
            and node.data.path == self.path.parent
            and (node is self._parent_node)
        ):
            label = Text.assemble(
                (self.ICON_PARENT, base_style),
                (" ", base_style),
                (self.LABEL_PARENT, style),
            )
            return label

        return super().render_label(node, base_style, style)

    async def _navigate(self, path: str | Path) -> None:
        """Navigate to another directory."""
        path = Path(path).expanduser().resolve()

        if not path.is_dir():
            return

        if path == self.path:
            return

        # watch_path handles reloading and inserting Parent.
        self.path = path

    async def on_directory_tree_directory_selected(
        self,
        event: DirectoryTree.DirectorySelected,
    ) -> None:
        """Navigate to the selected directory."""
        event.stop()
        await self._navigate(event.path)
