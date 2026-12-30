from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.css.query import NoMatches

from tampp.widgets import BaseTabPane, ListGroup, ListGroupItem
from tampp.utils import open_url, Toast
from tampp.screens import PhpIniScreen
from tampp.modals import AlertModal
from tampp.messages import ServerStatusChanged
from tampp.services import PhpService


class TabPhp(BaseTabPane):
    @property
    def service(self) -> PhpService:
        """Return the MariaDB service instance from the application."""

        return self.app.php

    def compose(self) -> ComposeResult:
        with VerticalScroll():
            with ListGroup("Status"):
                yield ListGroupItem(
                    id="item-php-status",
                    label="Status & Pid",
                    description=self._display(self.service.status.value),
                    info=self._display(self.service.pid),
                    variant=self.status_variant(),
                    on_click=self.show_alert,
                )

            with ListGroup("Info"):
                yield ListGroupItem(
                    label="Host",
                    description=self._display(self.service.host),
                    info="Php server hostname.",
                    on_click=self.show_alert,
                )

                yield ListGroupItem(
                    label="Port",
                    description=self._display(self.service.port),
                    info="Php server port.",
                    on_click=self.show_alert,
                )

                yield ListGroupItem(
                    label="Php version",
                    description=self._display(self.service.version),
                    info="Installed php version.",
                    on_click=self.show_alert,
                )

                yield ListGroupItem(
                    label="Php executable",
                    description=self._display(self.service.command),
                    info="Installed php path.",
                    on_click=self.show_alert,
                )

            with ListGroup("Quick links"):
                yield ListGroupItem(
                    label="Server url",
                    description=self._display(self.service.url),
                    on_click=self.open_url,
                )

                yield ListGroupItem(
                    label="Dashboard",
                    description=self._display(self.service.dashboard_url),
                    on_click=self.open_url,
                )

                yield ListGroupItem(
                    label="Php info",
                    description=self._display(self.service.info_url),
                    on_click=self.open_url,
                )

                yield ListGroupItem(
                    label="Phpmyadmin",
                    description=self._display(self.service.phpmyadmin_url),
                    on_click=self.open_url,
                )

            with ListGroup("Paths"):
                yield ListGroupItem(
                    label="Document root",
                    description=self._display(self.service.document_root),
                    on_click=self.open_path,
                )

                yield ListGroupItem(
                    label="Dashboard",
                    description=self._display(self.service.dashboard_path),
                    on_click=self.open_path,
                )

                yield ListGroupItem(
                    label="Temp directory",
                    description=self._display(self.service.temp_path),
                    on_click=self.open_path,
                )

                yield ListGroupItem(
                    label="Phpmyadmin",
                    description=self._display(self.service.phpmyadmin_path),
                    on_click=self.open_path,
                )

            with ListGroup("Configs"):
                yield ListGroupItem(
                    label="Config file (php.ini)",
                    description=self._display(self.service.ini_path),
                    on_click=self.open_php_ini_screen,
                )

                yield ListGroupItem(
                    label="Router",
                    description=self._display(self.service.router),
                    on_click=self.edit_file,
                )

            with ListGroup("Logs"):
                yield ListGroupItem(
                    label="Log file",
                    description=self._display(self.service.log_file),
                    on_click=self.show_log,
                )

                yield ListGroupItem(
                    label="Pid file",
                    description=self._display(self.service.pid_file),
                )

    def open_php_ini_screen(self, item: ListGroupItem) -> None:
        self.app.push_screen(PhpIniScreen())
