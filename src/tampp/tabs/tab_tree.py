from textual.app import ComposeResult
from textual.widgets import TabPane, Label, Tree


class TabTree(TabPane):
    def __init__(self, **kwargs):
        kwargs.setdefault("id", "tree")
        title = kwargs.pop("title", "Tree")

        self.tab_title = title

        super().__init__(title, **kwargs)

    def compose(self) -> ComposeResult:
        tree: Tree[str] = Tree("Dune")
        tree.root.expand()
        characters = tree.root.add("Characters", expand=True)
        characters.add_leaf("Paul")
        characters.add_leaf("Jessica")
        characters.add_leaf("Chani")
        yield tree
