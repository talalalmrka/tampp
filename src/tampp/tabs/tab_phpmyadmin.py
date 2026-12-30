from __future__ import annotations

from pathlib import Path

from textual.app import ComposeResult
from textual.containers import VerticalScroll

from tampp.models import InstallStatus
from tampp.services import PhpMyAdminService
from tampp.widgets import BaseTabPane, ListGroup, ListGroupItem
from tampp.modals.phpmyadmin_modal import PhpMyAdminModal


class TabPhpMyAdmin(BaseTabPane):
    """phpMyAdmin installation and configuration tab."""

    @property
    def service(self) -> PhpMyAdminService:
        """Return the phpMyAdmin service instance."""
        return self.app.phpmyadmin

    def compose(self) -> ComposeResult:
        with VerticalScroll():
            with ListGroup("Status"):
                yield ListGroupItem(
                    id="item-phpmyadmin-status",
                    label="Installation Status",
                    description=self.installation_status,
                    info="Click to manage phpMyAdmin installation.",
                    variant=self.status_variant,
                    on_click=self.open_manager,
                )

            with ListGroup("Info"):
                yield ListGroupItem(
                    id="item-phpmyadmin-version",
                    label="phpMyAdmin Version",
                    description=self._display(self.service.version),
                    info="Installed phpMyAdmin version.",
                    on_click=self.show_alert,
                )

            with ListGroup("Paths"):
                yield ListGroupItem(
                    id="item-phpmyadmin-config-dir",
                    label="Configuration Directory",
                    description=self._display(self.service.config_dir),
                    info="Tampp configuration directory.",
                    on_click=self.open_path,
                )

                yield ListGroupItem(
                    id="item-phpmyadmin-install-dir",
                    label="Installation Directory",
                    description=self._display(self.service.install_dir),
                    info="Installed phpMyAdmin application directory.",
                    on_click=self.open_path,
                )

                yield ListGroupItem(
                    id="item-phpmyadmin-config-file",
                    label="Configuration File",
                    description=self._display(self.config_file),
                    info="phpMyAdmin configuration file.",
                    on_click=self.edit_file,
                )

    @property
    def installation_status(self) -> str:
        if self.service.installed:
            return InstallStatus.INSTALLED.value

        return "Not installed"

    @property
    def status_variant(self) -> str:
        return "success" if self.service.installed else "warning"

    @property
    def config_file(self) -> Path:
        return self.service.install_dir / "config.inc.php"

    def open_manager(self, item: ListGroupItem) -> None:
        PhpMyAdminModal.open(
            self.app,
            service=self.service,
            callback=self.on_manager_finished,
        )
        # self.app.push_screen(
        #     PhpMyAdminModal(
        #         service=self.service,
        #     ),
        #     callback=self.on_manager_finished,
        # )

    def on_manager_finished(self, result: bool | None = None) -> None:
        self.refresh_items()

    def refresh_items(self) -> None:
        status = self.query_one(
            "#item-phpmyadmin-status",
            ListGroupItem,
        )

        status.set_description(self.installation_status)
        status.variant = self.status_variant

        version = self.query_one(
            "#item-phpmyadmin-version",
            ListGroupItem,
        )

        version.set_description(self._display(self.service.version))

        config_dir = self.query_one(
            "#item-phpmyadmin-config-dir",
            ListGroupItem,
        )

        config_dir.set_description(self._display(self.service.config_dir))

        install_dir = self.query_one(
            "#item-phpmyadmin-install-dir",
            ListGroupItem,
        )

        install_dir.set_description(self._display(self.service.install_dir))

        config_file = self.query_one(
            "#item-phpmyadmin-config-file",
            ListGroupItem,
        )

        config_file.set_description(self._display(self.config_file))
