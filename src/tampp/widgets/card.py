from __future__ import annotations
from textual.containers import Vertical

from tampp.utils import css_classes


class Card(Vertical):
    """A reusable list view with an optional title and items."""

    DEFAULT_CLASSES = "card"

    def __init__(
        self,
        title: str | None = None,
        subtitle: str | None = None,
        **kwargs,
    ):
        custom_classes = kwargs.pop("classes", None)

        kwargs["classes"] = css_classes("card", self.DEFAULT_CLASSES, custom_classes)

        super().__init__(**kwargs)

        self.border_title = title
        self.border_subtitle = subtitle
