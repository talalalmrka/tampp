from __future__ import annotations

import threading

from typing import Callable

from textual import on, work
from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.widgets import Button, ProgressBar, Static

from tampp.models import InstallStatus
from tampp.modals.modal import Modal, ModalDialog
from tampp.services import InstallationCancelled, ProgressCallback


InstallFunction = Callable[[ProgressCallback, threading.Event], str]


class InstallModal(Modal[bool]):
    """Run an installation in a worker and display its progress."""

    DEFAULT_CSS = """
    InstallModal .modal-dialog {
        width: 70;
        max-width: 95%;
        height: auto;
        padding: 1 2;
    }

    InstallModal #install-stage {
        height: auto;
        text-style: bold;
    }

    InstallModal #install-progress {
        width: 100%;
        margin: 1 0;
    }

    InstallModal #install-message {
        height: auto;
        color: $text-muted;
    }

    InstallModal #install-actions {
        height: auto;
        align-horizontal: right;
        margin-top: 1;
    }
    """

    def __init__(
        self,
        install: InstallFunction,
        name: str = "phpMyAdmin",
    ) -> None:
        super().__init__(
            title=f"Install {name}",
            dismissable=False,
        )

        self.install = install
        self.service_name = name
        self.cancel_event = threading.Event()
        self.finished = False
        self.success = False
        self.committing = False
        self.status = InstallStatus.IDLE

    def compose(self) -> ComposeResult:
        with ModalDialog():
            yield Static(
                "Preparing installation...",
                id="install-stage",
            )

            yield ProgressBar(
                total=100,
                show_eta=False,
                id="install-progress",
            )

            yield Static("", id="install-message")

            with Horizontal(id="install-actions"):
                yield Button("Cancel", id="install-cancel")

    def on_mount(self) -> None:
        super().on_mount()
        self.run_install()

    @work(thread=True, exclusive=True)
    def run_install(self) -> None:
        try:
            version = self.install(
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
                f"{self.service_name} {version} installed.",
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
        titles = {
            InstallStatus.IDLE: "Preparing installation...",
            InstallStatus.DOWNLOADING: f"Downloading {self.service_name}...",
            InstallStatus.EXTRACTING: "Extracting files...",
            InstallStatus.INSTALLING: "Installing...",
            InstallStatus.INSTALLED: "Installation completed.",
            InstallStatus.CANCELLED: "Installation cancelled.",
            InstallStatus.FAILED: "Installation failed.",
        }

        self.status = status

        if status in (
            InstallStatus.INSTALLING,
            InstallStatus.INSTALLED,
        ):
            self.committing = True
            self.query_one("#install-cancel", Button).disabled = True

        if self.cancel_event.is_set() and not self.committing:
            return

        self.query_one("#install-stage", Static).update(
            titles.get(status, status.value)
        )

        self.query_one("#install-message", Static).update(message)

        self.query_one("#install-progress", ProgressBar).update(progress=percent)

    def finish(
        self,
        success: bool,
        message: str,
        status: InstallStatus,
    ) -> None:
        self.finished = True
        self.success = success
        self.status = status

        titles = {
            InstallStatus.INSTALLED: "Installation completed.",
            InstallStatus.CANCELLED: "Installation cancelled.",
            InstallStatus.FAILED: "Installation failed.",
        }

        self.query_one("#install-stage", Static).update(
            titles.get(status, status.value)
        )

        self.query_one("#install-message", Static).update(message)

        button = self.query_one("#install-cancel", Button)
        button.label = "Close"
        button.variant = "success" if success else "default"
        button.disabled = False

    @on(Button.Pressed, "#install-cancel")
    def handle_cancel(self) -> None:
        if self.finished:
            self.dismiss(self.success)
            return

        if self.committing:
            return

        self.cancel_event.set()

        self.query_one("#install-stage", Static).update("Cancelling...")

        self.query_one("#install-cancel", Button).disabled = True
