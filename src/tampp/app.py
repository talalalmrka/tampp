from __future__ import annotations

import asyncio
from typing import Any, Callable

from textual.app import App, ComposeResult
from textual.containers import Grid, Vertical
from textual.css.query import NoMatches
from textual.widgets import (
    Button,
    Footer,
    Header,
    TabPane,
    Static,
    TabbedContent,
    Label,
)

from tampp.messages import ServerStatusChanged
from tampp.models import ServerStatus
from tampp.services import MariaDBService, PhpService, PhpMyAdminService
from tampp.tabs import (
    TabAbout,
    TabLog,
    TabMariadb,
    TabPhp,
    TabPhpMyAdmin,
    TabSettings,
    TabWidgets,
)
from tampp.utils import Toast, str_title, query_selector_one, query_selector
from tampp.widgets import BaseTabbedContent, BaseTabPane, Card, StatusCard


SelectOptions = list[tuple[str, str]]


class TamppApp(App):
    # CSS_PATH = "styles/app.tcss"
    CSS_PATH = [
        "styles/app.tcss",
        "styles/background.tcss",
        "styles/border.tcss",
        "styles/typography.tcss",
        "styles/spacing.tcss",
        "styles/position.tcss",
        "styles/sizes.tcss",
    ]
    BINDINGS = [
        ("q", "quit", "Quit"),
        ("s", "start_all", "Start all"),
        ("x", "stop_all", "Stop all"),
    ]

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)

        self.php = PhpService(post_message=self.post_message)
        self.mariadb = MariaDBService(post_message=self.post_message)
        self.phpmyadmin = PhpMyAdminService()
        self._busy_services: set[str] = set()
        self._batch_running = False

    def compose(self) -> ComposeResult:
        with Vertical(classes="app-header"):
            yield Header()

            with Card("Status"):
                with Grid(classes="status-grid"):
                    yield StatusCard(
                        "PHP Server",
                        id="php-status-card",
                        status=self.php.status,
                        pid=self.php.pid,
                    )

                    yield StatusCard(
                        "MariaDB Server",
                        id="mariadb-status-card",
                        status=self.mariadb.status,
                        pid=self.mariadb.pid,
                    )

                with Grid(classes="status-grid"):
                    yield Button(
                        "Start All",
                        id="start-all",
                        variant="success",
                        classes="status-btn",
                    )

                    yield Button(
                        "Stop All",
                        id="stop-all",
                        variant="error",
                        classes="status-btn",
                    )
        with Card("Details", classes="h-1fr bg-transparent"):
            with BaseTabbedContent(
                id="main-tabs",
            ):
                yield TabLog()
                yield TabPhp()
                yield TabPhpMyAdmin()
                yield TabMariadb()
                yield TabSettings()
                yield TabAbout()
                yield TabWidgets()

        yield Footer()

    def on_mount(self) -> None:
        self.refresh_services()
        self.set_interval(5, self.refresh_services)

    def _status_card(self, service: str) -> StatusCard | None:
        return query_selector_one(self, f"#{service}-status-card", StatusCard)

    def refresh_services(self) -> None:
        for name in ("php", "mariadb"):
            if name not in self._busy_services:
                self._get_service(name).refresh_status()

    @property
    def main_tabs(self) -> BaseTabbedContent | None:
        return query_selector_one(
            self,
            "#main-tabs",
            BaseTabbedContent,
        )

    @property
    def main_panes(self) -> list[TabPane]:
        tabs = self.main_tabs
        return tabs.get_panes() if tabs is not None else []

    # def _get_tabs(self) -> list[TabPane]:
    #     """Return the mounted main tab panes."""
    #     try:
    #         tabs = self.query_one("#main-tabs", BaseTabbedContent)
    #     except NoMatches:
    #         return []

    #     return list(tabs.query(TabPane))

    # def _get_tab_select_options(self) -> SelectOptions:
    #     """Build options for the tab selector."""
    #     options: SelectOptions = []

    #     for pane in self._get_tabs():
    #         if not pane.id:
    #             continue

    #         label = str(getattr(pane, "title", "") or str_title(pane.id))
    #         options.append((label, pane.id))

    #     return options

    @property
    def select_options(self) -> SelectOptions:
        tabs = self.main_tabs

        return tabs.get_pane_select_options() if tabs is not None else []

    # def _get_tab(self, tab_id: str) -> TabPane | None:
    #     """Return a mounted tab by its ID."""
    #     return next(
    #         (tab for tab in self._get_tabs() if tab.id == tab_id),
    #         None,
    #     )

    def _get_service(self, name: str) -> Any:
        if name == "php":
            return self.php

        if name == "mariadb":
            return self.mariadb

        raise ValueError(f"Unknown service: {name}")

    def _run_service_action(self, name: str, action: str) -> None:
        if self._batch_running or name in self._busy_services:
            return

        service = self._get_service(name)
        operation = getattr(service, action)

        self._busy_services.add(name)

        self.run_worker(
            self._execute_service_action(name, operation),
            group=f"service-{name}",
            exclusive=False,
        )

    async def _execute_service_action(
        self,
        name: str,
        operation: Callable[[], Any],
    ) -> None:
        try:
            await asyncio.get_running_loop().run_in_executor(
                None,
                operation,
            )
        except Exception as exc:
            Toast.error(
                self,
                {
                    "service": name,
                    "error": str(exc),
                },
                title="Service Error",
            )
        finally:
            self._busy_services.discard(name)
            self._get_service(name).refresh_status()

    def action_start_all(self) -> None:
        self._run_all("start")

    def action_stop_all(self) -> None:
        self._run_all("stop")

    def _run_all(self, action: str) -> None:
        if self._batch_running or self._busy_services:
            return

        self._batch_running = True

        self.run_worker(
            self._execute_all(action),
            group="batch",
            exclusive=False,
        )

    async def _execute_all(self, action: str) -> None:
        try:
            for name in ("php", "mariadb"):
                service = self._get_service(name)
                self._busy_services.add(name)

                await self._execute_service_action(
                    name,
                    getattr(service, action),
                )
        finally:
            self._batch_running = False

    def on_server_status_changed(
        self,
        event: ServerStatusChanged,
    ) -> None:
        card = self._status_card(event.service)

        if card is not None:
            card.set_status(event.status, event.pid)

        for pane in self.main_panes:
            handler = getattr(
                pane,
                "update_service_status",
                None,
            )

            if callable(handler):
                handler(event)

    def on_status_card_pressed(
        self,
        event: StatusCard.Pressed,
    ) -> None:
        card = event.control
        card_id = card.id

        if card_id not in ("php-status-card", "mariadb-status-card"):
            return

        name = card_id.removesuffix("-status-card")

        if self._batch_running or name in self._busy_services:
            return

        if card.status == ServerStatus.PENDING:
            return

        action = "stop" if card.status == ServerStatus.ON else "start"
        self._run_service_action(name, action)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        button_id = event.button.id

        if button_id == "start-all":
            self.action_start_all()
        elif button_id == "stop-all":
            self.action_stop_all()


def main() -> None:
    TamppApp().run()


if __name__ == "__main__":
    main()
