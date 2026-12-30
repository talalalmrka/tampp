from __future__ import annotations

from collections.abc import Mapping, Sequence, Set
from dataclasses import fields, is_dataclass
from enum import Enum
from pathlib import PurePath
from typing import Any

from rich.highlighter import ReprHighlighter
from rich.pretty import Pretty
from rich.text import Text

from textual.widget import Widget
from textual.widgets import Static


def normalize(
    data: Any,
    *,
    max_depth: int | None = 5,
    max_length: int | None = 100,
    depth: int = 0,
    seen: set[int] | None = None,
) -> Any:
    """Convert arbitrary objects into readable Python values."""

    if isinstance(data, Enum):
        return normalize(data.value)

    if data is None or isinstance(data, (str, int, float, bool, bytes)):
        return data

    if isinstance(data, PurePath):
        return str(data)

    if max_depth is not None and depth >= max_depth:
        return f"<{type(data).__name__}>"

    if seen is None:
        seen = set()

    identity = id(data)

    if identity in seen:
        return f"<Circular {type(data).__name__}>"

    seen.add(identity)

    def convert(value: Any) -> Any:
        return normalize(
            value,
            max_depth=max_depth,
            max_length=max_length,
            depth=depth + 1,
            seen=seen,
        )

    def limit(items: Any) -> list:
        from itertools import islice

        return list(islice(items, max_length))

    try:
        if isinstance(data, Widget):
            return {
                "__type__": type(data).__name__,
                "id": data.id,
                "classes": sorted(data.classes),
                "disabled": data.disabled,
                "mounted": data.is_mounted,
            }

        if isinstance(data, Mapping):
            return {key: convert(value) for key, value in limit(data.items())}

        if is_dataclass(data) and not isinstance(data, type):
            return {
                "__type__": type(data).__name__,
                **{
                    field.name: convert(getattr(data, field.name))
                    for field in fields(data)
                },
            }

        if isinstance(data, (Sequence, Set)):
            return [convert(value) for value in limit(data)]

        if isinstance(data, type) or callable(data):
            return repr(data)

        if hasattr(data, "__dict__"):
            return {
                "__type__": type(data).__name__,
                **{
                    key: convert(value)
                    for key, value in limit(vars(data).items())
                    if not key.startswith("_")
                },
            }

        return repr(data)

    except Exception:
        return f"<{type(data).__name__}>"

    finally:
        seen.discard(identity)


class Pre(Static):
    """Display arbitrary data in a readable preformatted form."""

    DEFAULT_CLASSES = "pre"

    def __init__(
        self,
        data: Any = "",
        *,
        indent: int = 2,
        expand_all: bool = True,
        max_depth: int | None = 5,
        max_length: int | None = 100,
        max_string: int | None = None,
        highlight: bool = True,
        markup: bool = False,
        id: str | None = None,
        classes: str | None = None,
        disabled: bool = False,
    ) -> None:
        self.data = data
        self.indent = indent
        self.expand_all = expand_all
        self.max_depth = max_depth
        self.max_length = max_length
        self.max_string = max_string
        self.highlight = highlight
        self.use_markup = markup

        super().__init__(
            self._format(data),
            id=id,
            classes=classes,
            disabled=disabled,
            markup=markup,
        )

    def _format(self, data: Any) -> Any:
        if isinstance(data, Text):
            return data

        if isinstance(data, str):
            if self.use_markup:
                return data

            return Text(
                data,
                overflow="fold",
                no_wrap=False,
            )

        return Pretty(
            normalize(
                data,
                max_depth=self.max_depth,
                max_length=self.max_length,
            ),
            indent_size=self.indent,
            expand_all=self.expand_all,
            max_depth=self.max_depth,
            max_length=self.max_length,
            max_string=self.max_string,
            highlighter=(ReprHighlighter() if self.highlight else None),
        )

    def update(self, data: Any = "") -> None:
        """Replace the displayed data."""
        self.data = data
        super().update(self._format(data))

    def clear(self) -> None:
        """Clear the displayed content."""
        self.update("")
