from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import TabPane, Label, ListView, ListItem

from tampp.widgets import BaseTabPane


class TabList(BaseTabPane):
    def compose(self) -> ComposeResult:
        with VerticalScroll():
            for l in range(1, 5):
                yield Label(f"List: {l}")
                yield ListView(
                    *[ListItem(Label(f"List: #{l} Item: #{i}")) for i in range(1, 10)],
                )
