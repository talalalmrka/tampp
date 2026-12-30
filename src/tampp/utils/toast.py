from __future__ import annotations

from dataclasses import fields, is_dataclass
from enum import Enum
from typing import Any, Literal

from rich.pretty import pretty_repr
from textual.app import App
from textual.widget import Widget


Severity = Literal["information", "warning", "error"]


class Toast:
    """Display formatted notifications in Textual."""

    @classmethod
    def format(cls, data: Any) -> str:
        if isinstance(data, Enum):
            return cls.format(data.value)

        if isinstance(data, str):
            return data

        if is_dataclass(data) and not isinstance(data, type):
            data = {
                field.name: getattr(data, field.name)
                for field in fields(data)
                if not field.name.startswith("_")
            }
        elif not isinstance(data, (dict, type)) and hasattr(data, "__dict__"):
            data = {
                key: value
                for key, value in vars(data).items()
                if not key.startswith("_")
            }

        if isinstance(data, dict):
            return (
                "\n".join(
                    f"{key}: {pretty_repr(cls._normalize(value), max_width=40)}"
                    for key, value in data.items()
                )
                or "{}"
            )

        return pretty_repr(cls._normalize(data), expand_all=True)

    @classmethod
    def _normalize(cls, value: Any) -> Any:
        if isinstance(value, Enum):
            return cls._normalize(value.value)

        if isinstance(value, dict):
            return {key: cls._normalize(item) for key, item in value.items()}

        if isinstance(value, list):
            return [cls._normalize(item) for item in value]

        if isinstance(value, tuple):
            return tuple(cls._normalize(item) for item in value)

        return value

    @classmethod
    def show(
        cls,
        app: App | Widget,
        data: Any,
        *,
        title: str = "Notification",
        severity: Severity = "information",
        timeout: float = 5,
    ) -> None:
        app.notify(
            cls.format(data),
            title=title,
            severity=severity,
            timeout=timeout,
            markup=False,
        )

    @classmethod
    def info(
        cls,
        app: App | Widget,
        data: Any,
        *,
        title: str = "Info",
        timeout: float = 5,
    ) -> None:
        cls.show(
            app,
            data,
            title=title,
            severity="information",
            timeout=timeout,
        )

    @classmethod
    def success(
        cls,
        app: App | Widget,
        data: Any,
        *,
        title: str = "Success",
        timeout: float = 5,
    ) -> None:
        cls.show(
            app,
            data,
            title=title,
            severity="information",
            timeout=timeout,
        )

    @classmethod
    def error(
        cls,
        app: App | Widget,
        data: Any,
        *,
        title: str = "Error",
        timeout: float = 8,
    ) -> None:
        cls.show(
            app,
            data,
            title=title,
            severity="error",
            timeout=timeout,
        )
