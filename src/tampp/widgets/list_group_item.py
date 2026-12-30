from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any, Literal

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.css.query import NoMatches
from textual.events import Click
from textual.widget import Widget
from textual.widgets import Label, ListItem, Static

ListGroupItemVariant = Literal[
    "normal",
    "primary",
    "success",
    "warning",
    "error",
    "info",
]


class ListGroupItem(ListItem):
    """A reusable resource list item."""

    DEFAULT_CLASSES = "list-group-item"
    ICON_ARROW = "❯"
    HAS_ARROW = False

    VALID_VARIANTS = {
        "normal",
        "primary",
        "success",
        "warning",
        "error",
        "info",
    }

    def __init__(
        self,
        label: str | None = None,
        description: str | None = None,
        info: str | None = None,
        start: Iterable[Widget] | None = None,
        end: Iterable[Widget] | None = None,
        *,
        variant: ListGroupItemVariant = "normal",
        on_click: Callable[[ListGroupItem], Any] | None = None,
        **kwargs: Any,
    ) -> None:
        self.label = label
        self.description = description
        self.info = info

        self.variant = variant if variant in self.VALID_VARIANTS else "normal"

        self.on_click_callback = on_click
        self._start = tuple(start or ())
        self._end = tuple(end or ())

        super_classes = self._normalize_classes("list-group-item")
        default_classes = self._normalize_classes(self.DEFAULT_CLASSES)
        custom_classes = self._normalize_classes(kwargs.pop("classes", None))

        classes = list(dict.fromkeys(super_classes + default_classes + custom_classes))

        if self.variant not in classes:
            classes.append(self.variant)

        if self.on_click_callback is not None or self.HAS_ARROW:
            if "has-arrow" not in classes:
                classes.append("has-arrow")

        kwargs["classes"] = " ".join(classes)

        super().__init__(**kwargs)

    @classmethod
    def _normalize_classes(cls, classes: Any) -> list[str]:
        if classes is None:
            return []

        if isinstance(classes, str):
            return classes.split()

        if isinstance(classes, Iterable):
            result: list[str] = []

            for item in classes:
                result.extend(cls._normalize_classes(item))

            return result

        return [str(classes)]

    def compose(self) -> ComposeResult:
        with Horizontal(classes="item-wrapper"):
            yield from self.compose_start()

            with Vertical(classes="item-content"):
                yield Label(
                    self.label or "",
                    id="item-label",
                    classes="item-label",
                )

                yield Label(
                    self.info or "",
                    id="item-info",
                    classes="item-info",
                )

                yield Static(
                    self.description or "",
                    id="item-description",
                    classes="item-description",
                )

            yield from self.compose_end()

            with Vertical(
                id="item-arrow-container",
                classes="item-arrow-container",
            ):
                yield Static(
                    self.ICON_ARROW,
                    id="item-arrow",
                    classes="item-arrow",
                )

    def on_mount(self) -> None:
        self._sync_visibility()

    def compose_start(self) -> ComposeResult:
        """Compose widgets before the item content."""
        yield from self._start

    def compose_end(self) -> ComposeResult:
        """Compose widgets after the item content."""
        yield from self._end

    def _sync_visibility(self) -> None:
        self.query_one("#item-label", Label).display = bool(self.label)
        self.query_one("#item-info", Label).display = bool(self.info)
        self.query_one("#item-description", Static).display = bool(self.description)

        self.mount_arrow()

    def mount_arrow(self) -> None:
        try:
            container = self.query_one(
                "#item-arrow-container",
                Vertical,
            )
        except NoMatches:
            return

        container.display = self.on_click_callback is not None or self.HAS_ARROW

    def set_label(self, label: str | None) -> None:
        """Update or hide the item label."""
        self.label = label

        if self.is_mounted:
            widget = self.query_one("#item-label", Label)
            widget.update(label or "")
            widget.display = bool(label)

    def set_description(self, description: str | None) -> None:
        """Update or hide the item description."""
        self.description = description

        if self.is_mounted:
            widget = self.query_one("#item-description", Static)
            widget.update(description or "")
            widget.display = bool(description)

    def set_info(self, info: str | None) -> None:
        """Update or hide the item info."""
        self.info = info

        if self.is_mounted:
            widget = self.query_one("#item-info", Label)
            widget.update(info or "")
            widget.display = bool(info)

    def set_variant(self, variant: ListGroupItemVariant) -> None:
        """Update the item variant class."""
        if variant not in self.VALID_VARIANTS:
            raise ValueError(f"Invalid ListGroupItem variant: {variant}")

        if self.variant == variant:
            return

        self.remove_class(*self.VALID_VARIANTS)
        self.variant = variant
        self.add_class(variant)

    def set_arrow(self, visible: bool) -> None:
        """Force the arrow to be visible or allow it to be hidden."""
        self.HAS_ARROW = visible

        self.set_class(
            visible or self.on_click_callback is not None,
            "has-arrow",
        )

        if self.is_mounted:
            self.mount_arrow()

    def on_click(self, event: Click) -> None:
        if self.on_click_callback is not None:
            self.on_click_callback(self)
