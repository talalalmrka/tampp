from __future__ import annotations
from textual.widgets import ListView


class ListGroup(ListView):
    """A reusable list view with an optional title and items."""

    DEFAULT_CLASSES = "list-group"

    def __init__(
        self,
        title: str | None = None,
        subtitle: str | None = None,
        **kwargs,
    ):
        super().__init__(**kwargs)

        self.border_title = title
        self.border_subtitle = subtitle
