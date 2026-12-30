from __future__ import annotations

from typing import Any

from textual import events
from textual.app import ComposeResult
from textual.containers import Container
from textual.message import Message
from textual.widgets import Static

from tampp.models import ServerStatus


class StatusCard(Container):
    DEFAULT_CLASSES = "status-card"

    class Pressed(Message):
        """Posted when a status card is clicked."""

        def __init__(self, status_card: StatusCard) -> None:
            super().__init__()
            self.status_card = status_card

        @property
        def control(self) -> StatusCard:
            """Return the status card that was clicked."""
            return self.status_card

    def __init__(
        self,
        title: str,
        id: str,
        status: ServerStatus = ServerStatus.OFF,
        pid: int | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(id=id, **kwargs)

        self.title = title
        self.status = status
        self.pid = pid if status == ServerStatus.ON else None

    def compose(self) -> ComposeResult:
        yield Static(
            self.title,
            classes="status-card-title",
        )

        yield Static(
            self._status_text(),
            classes="status-card-indicator",
        )

    def on_mount(self) -> None:
        self._update_status_classes()

    def _status_text(self) -> str:
        text = f"● {self.status.value.upper()}"

        if self.status == ServerStatus.ON and self.pid is not None:
            text += f"  ·  PID: {self.pid}"

        return text

    def _update_status_classes(self) -> None:
        self.remove_class(*(item.value.lower() for item in ServerStatus))
        self.add_class(self.status.value.lower())

    def set_status(
        self,
        status: ServerStatus,
        pid: int | None = None,
    ) -> None:
        self.status = status
        self.pid = pid if status == ServerStatus.ON else None

        self.query_one(
            ".status-card-indicator",
            Static,
        ).update(self._status_text())

        self._update_status_classes()

    def on_click(self, event: events.Click) -> None:
        event.stop()
        self.post_message(self.Pressed(self))
