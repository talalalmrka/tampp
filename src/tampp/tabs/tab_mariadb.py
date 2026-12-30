from __future__ import annotations

import platform as system_platform

from textual.app import ComposeResult
from textual.widgets import TabPane
from textual.containers import VerticalScroll

from tampp.config import settings
from tampp.services import MariaDBService
from tampp.widgets import BaseTabPane, ListGroup, ListGroupItem
from tampp.modals import AlertModal


class TabMariadb(BaseTabPane):
    """MariaDB service information tab."""

    @property
    def service(self) -> MariaDBService:
        """Return the MariaDB service instance from the application."""

        return self.app.mariadb

    def compose(self) -> ComposeResult:
        with VerticalScroll():
            with ListGroup("Status"):
                yield ListGroupItem(
                    id="item-mariadb-status",
                    label="Status & Pid",
                    description=self._display(self.service.status.value),
                    info=self._display(self.service.pid),
                    variant=self.status_variant(),
                    on_click=self.dd,
                )

                yield ListGroupItem(
                    id="item-mariadb-server-pid",
                    label="Server Pid",
                    description=self._display(self.service.server_pid()),
                    info="PID reported by MariaDB.",
                    on_click=self.show_alert,
                )

            with ListGroup("Info"):
                yield ListGroupItem(
                    label="System",
                    description=system_platform.system(),
                    info="Current operating system.",
                )

                yield ListGroupItem(
                    label="Host",
                    description=self._display(settings.get("mariadb.host")),
                    info="MariaDB server hostname.",
                )

                yield ListGroupItem(
                    label="Port",
                    description=self._display(settings.get("mariadb.port")),
                    info="MariaDB server port.",
                )

                yield ListGroupItem(
                    label="MariaDB Version",
                    description=self._display(self.service.version),
                    info="Installed MariaDB server version.",
                )

                yield ListGroupItem(
                    label="Server Executable",
                    description=self._display(self.service.command),
                    info="Discovered MariaDB server executable.",
                )

                yield ListGroupItem(
                    label="Data Directory",
                    description=self._display(self.service.datadir),
                    info="MariaDB database files directory.",
                )

            with ListGroup("Paths"):
                yield ListGroupItem(
                    label="Configuration Directory",
                    description=self._display(self.service.config_dir),
                    info="Tampp MariaDB service configuration directory.",
                    # path=service.config_dir,
                )

                yield ListGroupItem(
                    label="Process PID File",
                    description=self._display(self.service.process_pid_file),
                    info="Managed process PID file.",
                    # path=service.process_pid_file,
                )

                yield ListGroupItem(
                    label="Server PID File",
                    description=self._display(self.service.server_pid_file),
                    info="MariaDB server PID file.",
                    # path=service.server_pid_file,
                )

                yield ListGroupItem(
                    label="Server Log",
                    description=self._display(self.service.log_file),
                    info="MariaDB process output log.",
                    # path=service.log_file,
                )
