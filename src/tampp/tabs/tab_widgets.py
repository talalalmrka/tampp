from datetime import datetime
from textual import on
from textual.app import ComposeResult
from textual.timer import Timer
from textual.widgets import (
    TabPane,
    Label,
    Collapsible,
    DataTable,
    Digits,
    Input,
    LoadingIndicator,
    Placeholder,
    ProgressBar,
    Button,
)
from textual.containers import VerticalScroll

from tampp.widgets import Card, Hello, BaseTabbedContent


class TabWidgets(TabPane):
    TABLE_ROWS = [
        ("lane", "swimmer", "country", "time"),
        (4, "Joseph Schooling", "Singapore", 50.39),
        (2, "Michael Phelps", "United States", 51.14),
        (5, "Chad le Clos", "South Africa", 51.14),
        (6, "László Cseh", "Hungary", 51.14),
        (3, "Li Zhuhao", "China", 51.26),
        (8, "Mehdy Metella", "France", 51.58),
        (7, "Tom Shields", "United States", 51.73),
        (1, "Aleksandr Sadovnikov", "Russia", 51.84),
        (10, "Darren Burns", "Scotland", 51.84),
    ]

    progress_timer: Timer

    def __init__(self, **kwargs):
        kwargs.setdefault("id", "widgets")
        title = kwargs.pop("title", "Widgets")

        self.tab_title = title

        super().__init__(title, **kwargs)

    def on_mount(self) -> None:
        self.mount_table()
        self.mount_clock()
        self.mount_progress()

    def mount_table(self) -> None:
        table = self.query_one(DataTable)
        table.add_columns(*self.TABLE_ROWS[0])
        table.add_rows(self.TABLE_ROWS[1:])

    def mount_clock(self) -> None:
        self.update_clock()
        self.set_interval(1, self.update_clock)

    def update_clock(self) -> None:
        clock = datetime.now().time()
        self.query_one(Digits).update(f"{clock:%T}")

    def mount_progress(self) -> None:
        self.progress_timer = self.set_interval(1 / 10, self.make_progress, pause=True)

    def make_progress(self) -> None:
        """Called automatically to advance the progress bar."""
        self.query_one("#test-progress-bar", ProgressBar).advance(1)

    @on(Button.Pressed, "#progress-start")
    def progress_start(self) -> None:
        """Start the progress tracking."""
        self.query_one(ProgressBar).update(total=100)
        self.progress_timer.resume()

    def compose(self) -> ComposeResult:
        with VerticalScroll():
            with Card(title="Collapsible"):
                with Collapsible(title="Contents 1", collapsed=False):
                    yield Label("Hello, world.")

                with Collapsible(title="Contents 2", collapsed=True):
                    yield Label("Hello, world.")

            with Card(title="Datatable"):
                yield DataTable()

            with Card(title="Digits (clock)"):
                yield Digits("", id="clock")

            with Card("Input"):
                yield Input(placeholder="First Name")
                yield Input(placeholder="Last Name")

            with Card("Loading indicator"):
                yield LoadingIndicator()

            with Card("Placeholder"):
                yield Placeholder("This is a custom label for p1.", variant="size")

            with Card("Border title"):
                yield Hello()

            with Card("Remember Tabs"):
                with BaseTabbedContent(id="remember_tabs"):
                    for i in range(1, 5):
                        with TabPane(
                            f"Tab {i}",
                            id=f"remember-tab-{i}",
                        ):
                            yield Label(f"Tab {i} Content")

            with Card("Progress Bar"):
                yield ProgressBar(
                    id="test-progress-bar",
                    total=100,
                    # show_eta=False,
                )

                yield Button(
                    "Start",
                    id="progress-start",
                )
