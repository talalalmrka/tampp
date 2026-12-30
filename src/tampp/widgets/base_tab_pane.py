from __future__ import annotations

import re

from textual.content import ContentType
from textual.css.query import NoMatches
from textual.widget import Widget
from textual.widgets import Label, TabPane

from tampp.messages import ServerStatusChanged
from tampp.modals import AlertModal
from tampp.models import ServerStatus
from tampp.screens import CodeEditorScreen, DirectoryTreeScreen, LogScreen
from tampp.utils import css_classes, open_url, edit_file
from tampp.widgets.list_group_item import ListGroupItem, ListGroupItemVariant
from tampp.widgets.pre import Pre


class BaseTabPane(TabPane):
    """Base class for application tab panes."""

    def __init__(
        self,
        title: ContentType | None = None,
        *children: Widget,
        name: str | None = None,
        id: str | None = None,
        classes: str | None = None,
        disabled: bool = False,
    ):
        tab_name = self._get_tab_name()

        if title is None:
            title = self._format_title(tab_name)

        if id is None:
            id = f"tab-{self._slug(tab_name)}"

        classes = css_classes(
            "tab-pane",
            "base-tab-pane",
            self.DEFAULT_CLASSES,
            classes,
        )

        super().__init__(
            title,
            *children,
            name=name,
            id=id,
            classes=classes,
            disabled=disabled,
        )

    def _get_tab_name(self) -> str:
        """Extract the tab name from the class name."""

        name = type(self).__name__

        name = re.sub(r"^Tab(?=[A-Z]|$)", "", name)
        name = re.sub(r"(?:TabPane|Tab)$", "", name)

        return name or "Tab"

    @staticmethod
    def _split_name(name: str) -> list[str]:
        """Split a PascalCase name into words."""

        name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", name)
        name = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", name)

        return name.split()

    @classmethod
    def _format_title(cls, name: str) -> str:
        """Generate a readable tab title."""

        names = {
            "php": "PHP",
            "mariadb": "MariaDB",
            "mysql": "MySQL",
            "phpmyadmin": "phpMyAdmin",
            "ini": "INI",
        }

        return " ".join(
            names.get(word.lower(), word.capitalize()) for word in cls._split_name(name)
        )

    @classmethod
    def _slug(cls, name: str) -> str:
        """Convert a class name into a CSS-compatible slug."""

        return "-".join(cls._split_name(name)).lower()

    @staticmethod
    def _display(value, fallback: str = "--") -> str:
        """Convert a value into displayable text."""

        if value is None or value == "":
            return fallback

        return str(value)

    def status_variant(
        self, status: ServerStatus | None = None
    ) -> ListGroupItemVariant:
        _status = status if status is not None else self.service.status
        if _status == ServerStatus.ON:
            return "success"
        elif _status == ServerStatus.PENDING:
            return "warning"
        elif _status == ServerStatus.OFF:
            return "error"
        else:
            return "normal"

    @property
    def service_name(self) -> str | None:
        return getattr(getattr(self, "service", None), "name", None)

    def open_url(self, item: ListGroupItem) -> None:
        if not item.description:
            return

        self.notify(f"Opening URL: {item.description}")
        open_url(item.description)

    def open_path(self, item: ListGroupItem) -> None:
        if not item.description:
            return

        DirectoryTreeScreen.open(
            self.app,
            path=item.description,
        )

    def edit_file(self, item: ListGroupItem) -> None:
        if not item.description:
            self.notify("Item description not found", severity="error")
            return

        edit_file(
            self.app,
            path=item.description,
        )

        # CodeEditorScreen.open(
        #     self.app,
        #     path=item.description,
        # )

    def show_alert(self, item: ListGroupItem) -> None:
        AlertModal.show(
            self.app,
            message=[
                Label(item.description, classes="text-accent"),
                Label(item.info, classes="text-muted"),
            ],
            title=item.label,
            variant=item.variant,
        )

    def dd(self, item: ListGroupItem) -> None:
        AlertModal.show(
            self.app,
            message=Pre(item),
            title=item.label,
            variant=item.variant,
        )

    def show_log(self, item: ListGroupItem) -> None:
        LogScreen.open(
            self.app,
            path=item.description,
            highlight=True,
            wrap=True,
            markup=True,
        )

    def update_service_status(
        self,
        event: ServerStatusChanged,
    ) -> None:
        if event.service != self.service_name:
            return

        try:
            status_item = self.query_one(
                f"#item-{event.service}-status",
                ListGroupItem,
            )
        except NoMatches:
            return

        status_item.set_description(self._display(event.status.value))
        status_item.set_info(self._display(event.pid))
        status_item.set_variant(self.status_variant(event.status))
