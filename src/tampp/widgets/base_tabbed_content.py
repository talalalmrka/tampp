from __future__ import annotations

from textual import events
from textual.app import ComposeResult
from textual.content import ContentType
from textual.widgets import TabbedContent, TabPane, Tabs

from tampp.config.settings import settings
from tampp.utils import css_classes, str_title
from tampp.widgets.pre import Pre
from tampp.models import SelectOptions


class BaseTabbedContent(TabbedContent):
    """TabbedContent with optional persistence and arrow navigation."""

    DEFAULT_CLASSES = "base-tabbed-content"

    def __init__(
        self,
        *titles: ContentType,
        initial: str = "",
        name: str | None = None,
        id: str | None = None,
        classes: str | None = None,
        disabled: bool = False,
        remember: bool = True,
        arrows_navigate: bool = True,
        settings_namespace: str = "ui.active_tabs",
        **kwargs,
    ) -> None:
        self._remember = remember
        self._arrows_navigate = arrows_navigate
        self._settings_namespace = settings_namespace
        self._restoring = remember and bool(id)

        classes = css_classes(
            "tabbed-content",
            "base-tabbed-content",
            self.DEFAULT_CLASSES,
            classes,
        )

        super().__init__(
            *titles,
            initial=initial,
            name=name,
            id=id,
            classes=classes,
            disabled=disabled,
            **kwargs,
        )

    @property
    def _state_key(self) -> str | None:
        if not self.id:
            return None

        return f"{self._settings_namespace}.{self.id}"

    @property
    def _can_remember(self) -> bool:
        return self._remember and bool(self._state_key)

    def load_saved_tab(self) -> str | None:
        if not self._can_remember:
            return None

        value = settings.get(self._state_key)

        return value if isinstance(value, str) else None

    def save_active_tab(self, tab_id: str) -> None:
        if not self._can_remember or not tab_id:
            return

        if self.load_saved_tab() != tab_id:
            settings.update(self._state_key, tab_id)

    def get_panes(self) -> list[TabPane]:
        """Return panes owned by this tabbed content."""
        return [
            pane
            for pane in self.query(TabPane)
            if next(
                (
                    ancestor
                    for ancestor in pane.ancestors
                    if isinstance(ancestor, TabbedContent)
                ),
                None,
            )
            is self
        ]

    def get_pane_ids(self) -> list[str]:
        """Return IDs of panes owned by this tabbed content."""
        return [pane.id for pane in self.get_panes() if pane.id]

    def get_pane_select_options(self) -> SelectOptions:
        """Build options for the tab selector."""
        options: SelectOptions = []

        for pane in self.get_panes():
            if not pane.id:
                continue

            label = str(getattr(pane, "title", "") or str_title(pane.id))
            options.append((label, pane.id))

        return options

    def activate_saved_tab(self) -> None:
        """Restore the saved tab after mounting."""
        pane_ids = self.get_pane_ids()
        saved_id = self.load_saved_tab()

        if not pane_ids:
            self._restoring = False
            return

        if saved_id in pane_ids:
            self.active = saved_id
        elif self.active not in pane_ids:
            self.active = pane_ids[0]

        self.call_after_refresh(self.finish_restore)

    def finish_restore(self) -> None:
        """Enable persistence after initial activation."""
        self._restoring = False

        if self.active in self.get_pane_ids():
            self.save_active_tab(self.active)

    def on_mount(self) -> None:
        if self._can_remember:
            self.call_after_refresh(self.activate_saved_tab)

    def on_tabbed_content_tab_activated(
        self,
        event: TabbedContent.TabActivated,
    ) -> None:
        if event.tabbed_content is not self:
            return

        if self._restoring or not self._can_remember:
            return

        if event.pane and event.pane.id:
            self.save_active_tab(event.pane.id)

    def on_key(self, event: events.Key) -> None:
        if not self._arrows_navigate:
            return

        if event.key not in ("left", "right"):
            return

        focused = self.app.focused

        if not isinstance(focused, Tabs):
            return

        owner = next(
            (
                ancestor
                for ancestor in focused.ancestors
                if isinstance(ancestor, TabbedContent)
            ),
            None,
        )

        if owner is not self:
            return

        pane_ids = self.get_pane_ids()

        if not pane_ids:
            return

        if self.active not in pane_ids:
            self.active = pane_ids[0]
        else:
            index = pane_ids.index(self.active)
            direction = -1 if event.key == "left" else 1
            self.active = pane_ids[(index + direction) % len(pane_ids)]

        event.stop()
        event.prevent_default()
