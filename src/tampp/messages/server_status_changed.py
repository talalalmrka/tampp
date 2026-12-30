from __future__ import annotations

from typing import Optional

from textual.message import Message

from tampp.models import ServerStatus


class ServerStatusChanged(Message):
    """Notify listeners when a managed server changes status."""

    def __init__(
        self,
        service: str,
        status: ServerStatus,
        pid: Optional[int] = None,
    ) -> None:
        super().__init__()

        self.service = service
        self.status = status
        self.pid = pid
