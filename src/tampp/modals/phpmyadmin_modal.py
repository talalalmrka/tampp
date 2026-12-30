from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any

from textual import on, work
from textual.app import App, ComposeResult
from textual.containers import Vertical, Horizontal
from textual.widgets import Button, ProgressBar, Static

from tampp.models import InstallStatus
from tampp.modals import confirm
from tampp.modals.modal import Modal, ModalDialog
from tampp.services import InstallationCancelled, PhpMyAdminService


class PhpMyAdminModal(Modal[bool]):
    """Manage phpMyAdmin installation and removal."""

    DEFAULT_CSSS = """
    PhpMyAdminModal .modal-dialog {
        width: 70;
        max-width: 95%;
        height: auto;
        padding: 1 2;
    }

    PhpMyAdminModal #install-stage {
        height: auto;
        text-style: bold;
    }

    PhpMyAdminModal #install-progress {
        width: 100%;
        margin: 1 0;
    }

    PhpMyAdminModal #install-message {
        height: auto;
        color: $text-muted;
    }

    PhpMyAdminModal #install-actions {
        height: auto;
        align-horizontal: right;
        margin-top: 1;
    }

    PhpMyAdminModal #install-uninstall {
        margin-right: 2;
    }
    """

    def __init__(
        self,
        service: PhpMyAdminService,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            title="Manage phpMyAdmin",
            dismissable=False,
            **kwargs,
        )

        self.service = service

        self.cancel_event = threading.Event()

        self.status = service.status
        self.finished = False
        self.success = False
        self.committing = False
        self.busy = False

    @classmethod
    def open(
        cls,
        app: App,
        service: PhpMyAdminService,
        *,
        callback: Callable[[bool], None] | None = None,
        **kwargs: Any,
    ) -> None:
        """Open the phpMyAdmin manager."""

        app.push_screen(
            cls(
                service=service,
                **kwargs,
            ),
            callback=callback,
        )

    def compose(self) -> ComposeResult:
        installed = self.service.installed

        with ModalDialog():
            with Vertical(classes="modal-body"):
                yield Static(
                    self.initial_message,
                    id="install-stage",
                )

                yield ProgressBar(
                    total=100,
                    show_eta=False,
                    id="install-progress",
                    classes="w-full",
                )

                yield Static(
                    self.initial_description,
                    id="install-message",
                )

            with Horizontal(classes="modal-footer"):
                yield Button(
                    "Uninstall",
                    id="install-uninstall",
                    variant="error",
                )

                yield Button(
                    "Reinstall" if installed else "Install",
                    id="install-start",
                    variant="warning" if installed else "success",
                )

                yield Button(
                    "Cancel",
                    id="install-cancel",
                    variant="warning",
                )

                yield Button(
                    "Close",
                    id="install-close",
                )

    @property
    def initial_message(self) -> str:
        if self.service.installed:
            return "phpMyAdmin is installed."

        return "phpMyAdmin is not installed."

    @property
    def initial_description(self) -> str:
        version = self.service.version

        if version:
            return f"Installed version: {version}"

        return "Install phpMyAdmin to start using it."

    def on_mount(self) -> None:
        super().on_mount()

        self.query_one("#install-progress", ProgressBar).display = False

        self.query_one(
            "#install-uninstall",
            Button,
        ).display = self.service.installed

        self.query_one("#install-cancel", Button).display = False

    def set_busy(self, busy: bool) -> None:
        self.busy = busy

        installed = self.service.installed

        self.query_one("#install-start", Button).display = not busy

        self.query_one("#install-uninstall", Button).display = not busy and installed

        self.query_one("#install-close", Button).display = not busy

        cancellable = (
            busy
            and not self.committing
            and self.status
            in (
                InstallStatus.DOWNLOADING,
                InstallStatus.EXTRACTING,
            )
        )

        self.query_one("#install-cancel", Button).display = cancellable

        self.query_one("#install-progress", ProgressBar).display = (
            busy and self.status != InstallStatus.UNINSTALLING
        )

    def start_operation(
        self,
        status: InstallStatus,
        message: str,
    ) -> None:
        if self.busy:
            return

        self.finished = False
        self.success = False
        self.committing = False

        self.cancel_event.clear()
        self.status = status

        self.set_busy(True)

        self.query_one("#install-stage", Static).update(message)

        self.query_one("#install-message", Static).update("")

        self.query_one("#install-progress", ProgressBar).update(progress=0)

    @on(Button.Pressed, "#install-start")
    def handle_install(self) -> None:
        if self.busy:
            return

        self.start_operation(
            InstallStatus.DOWNLOADING,
            "Preparing phpMyAdmin installation...",
        )

        self.run_install()

    @work(thread=True, exclusive=True)
    def run_install(self) -> None:
        try:
            version = self.service.install(
                self.report_progress,
                self.cancel_event,
            )

        except InstallationCancelled:
            self.app.call_from_thread(
                self.finish,
                False,
                "Installation cancelled.",
                InstallStatus.CANCELLED,
            )

        except Exception as exc:
            self.app.call_from_thread(
                self.finish,
                False,
                f"Installation failed: {exc}",
                InstallStatus.FAILED,
            )

        else:
            self.app.call_from_thread(
                self.finish,
                True,
                f"phpMyAdmin {version} installed successfully.",
                InstallStatus.INSTALLED,
            )

    def report_progress(
        self,
        status: InstallStatus,
        percent: float,
        message: str,
    ) -> None:
        self.app.call_from_thread(
            self.update_progress,
            status,
            percent,
            message,
        )

    def update_progress(
        self,
        status: InstallStatus,
        percent: float,
        message: str,
    ) -> None:
        if not self.busy or self.finished:
            return

        if self.cancel_event.is_set() and not self.committing:
            return

        self.status = status

        if status in (
            InstallStatus.INSTALLING,
            InstallStatus.INSTALLED,
        ):
            self.committing = True

        titles = {
            InstallStatus.IDLE: "Preparing...",
            InstallStatus.DOWNLOADING: "Downloading phpMyAdmin...",
            InstallStatus.EXTRACTING: "Extracting files...",
            InstallStatus.INSTALLING: "Installing phpMyAdmin...",
            InstallStatus.INSTALLED: "Installation completed.",
            InstallStatus.CANCELLED: "Installation cancelled.",
            InstallStatus.FAILED: "Installation failed.",
            InstallStatus.UNINSTALLING: "Removing phpMyAdmin...",
        }

        self.query_one("#install-stage", Static).update(
            titles.get(status, status.value)
        )

        self.query_one("#install-message", Static).update(message)

        self.query_one("#install-progress", ProgressBar).update(progress=percent)

        self.set_busy(True)

    @on(Button.Pressed, "#install-uninstall")
    def handle_uninstall(self) -> None:
        if self.busy:
            return

        confirm(
            app=self.app,
            title="Uninstall phpMyAdmin",
            message=(
                "Are you sure you want to uninstall phpMyAdmin?\n"
                "This will remove its installation files and configuration."
            ),
            confirm_label="Uninstall",
            cancel_label="Cancel",
            callback=self.on_uninstall_confirmed,
        )

    def on_uninstall_confirmed(
        self,
        confirmed: bool | None,
    ) -> None:
        if confirmed is not True or self.busy:
            return

        self.start_operation(
            InstallStatus.UNINSTALLING,
            "Removing phpMyAdmin...",
        )

        self.run_uninstall()

    @work(thread=True, exclusive=True)
    def run_uninstall(self) -> None:
        try:
            self.service.uninstall()

        except Exception as exc:
            self.app.call_from_thread(
                self.finish,
                False,
                f"Uninstallation failed: {exc}",
                InstallStatus.FAILED,
            )

        else:
            self.app.call_from_thread(
                self.finish,
                True,
                "phpMyAdmin was removed successfully.",
                InstallStatus.IDLE,
            )

    def finish(
        self,
        success: bool,
        message: str,
        status: InstallStatus,
    ) -> None:
        self.finished = True
        self.success = success
        self.status = status
        self.committing = False

        self.set_busy(False)

        titles = {
            InstallStatus.INSTALLED: "Installation completed.",
            InstallStatus.IDLE: "Uninstallation completed.",
            InstallStatus.CANCELLED: "Installation cancelled.",
            InstallStatus.FAILED: "Operation failed.",
        }

        self.query_one("#install-stage", Static).update(
            titles.get(status, status.value)
        )

        self.query_one("#install-message", Static).update(message)

        installed = self.service.installed

        start_button = self.query_one("#install-start", Button)

        start_button.label = "Reinstall" if installed else "Install"

        start_button.variant = "warning" if installed else "success"

        self.query_one("#install-uninstall", Button).display = installed

        self.query_one("#install-progress", ProgressBar).update(
            progress=100 if success and installed else 0
        )

    @on(Button.Pressed, "#install-cancel")
    def handle_cancel(self) -> None:
        if not self.busy or self.committing:
            return

        if self.status not in (
            InstallStatus.DOWNLOADING,
            InstallStatus.EXTRACTING,
        ):
            return

        self.cancel_event.set()

        self.query_one("#install-cancel", Button).display = False

        self.query_one("#install-stage", Static).update("Cancelling...")

        self.query_one("#install-message", Static).update(
            "Please wait while the current operation is cancelled."
        )

    @on(Button.Pressed, "#install-close")
    def handle_close(self) -> None:
        if self.busy:
            return

        self.dismiss(self.success)
