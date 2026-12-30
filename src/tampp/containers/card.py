from __future__ import annotations

from collections.abc import Iterable

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widget import Widget
from textual.widgets import Label


WidgetInput = Widget | Iterable[Widget] | None


class Card(Vertical):
    """A reusable card widget with optional header and footer."""

    DEFAULT_CLASSES = "card"

    def __init__(
        self,
        title: str | None = None,
        *,
        header: WidgetInput = None,
        footer: WidgetInput = None,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)

        self._header_widgets = self._normalize_widgets(header)
        self._footer_widgets = self._normalize_widgets(footer)

        self._header = Horizontal(classes="card-header")
        self._content = Vertical(classes="card-body")
        self._footer = Horizontal(classes="card-footer")

        # Create a default header when only a title is provided.
        if title and header is None:
            self._header_widgets.append(Label(title, classes="card-title"))

    @staticmethod
    def _normalize_widgets(
        widgets: WidgetInput,
    ) -> list[Widget]:
        """Normalize a widget or iterable into a list."""
        if widgets is None:
            return []

        if isinstance(widgets, Widget):
            return [widgets]

        return list(widgets)

    def compose(self) -> ComposeResult:
        """Compose the card layout."""
        if self._header_widgets:
            yield self._header

        yield self._content

        if self._footer_widgets:
            yield self._footer

    def on_mount(self) -> None:
        """Mount header and footer widgets."""
        if self._header_widgets:
            self._header.mount(*self._header_widgets)

        if self._footer_widgets:
            self._footer.mount(*self._footer_widgets)

    def compose_add_child(self, widget: Widget) -> None:
        """Add regular children to the card body."""
        self._content.compose_add_child(widget)

    def add_header(self, *widgets: Widget) -> None:
        """Add widgets to the header."""
        if not self._header.is_mounted:
            self.mount(self._header)

        self._header.mount(*widgets)

    def add_footer(self, *widgets: Widget) -> None:
        """Add widgets to the footer."""
        if not self._footer.is_mounted:
            self.mount(self._footer)

        self._footer.mount(*widgets)
