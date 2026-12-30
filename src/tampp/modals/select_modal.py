from __future__ import annotations

from typing import Any, Iterable

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.events import Click
from textual.screen import ModalScreen
from textual.widgets import Label, ListItem, ListView

from tampp.modals.modal import Modal, ModalDialog


class SelectOption(ListItem):
    """A selectable option in the selection list."""

    DEFAULT_CLASSES = "select-option"

    def __init__(
        self,
        label: str,
        selected: bool = False,
        **kwargs: Any,
    ) -> None:
        self.option_label = label
        self.selected = selected

        super().__init__(**kwargs)

    def compose(self) -> ComposeResult:
        with Horizontal(classes="select-option-content"):
            yield Label(
                "✓" if self.selected else "",
                classes="select-option-indicator",
            )
            yield Label(
                self.option_label,
                classes="select-option-label",
            )


class SelectModal(Modal[Any]):
    """A reusable dialog for selecting an option."""

    # DEFAULT_CLASSES = "modal-overlay"

    def __init__(
        self,
        options: Iterable[tuple[str, Any]],
        value: Any = None,
        **kwargs,
    ) -> None:
        kwargs.setdefault("title", "Select an option")
        super().__init__(**kwargs)

        self.options = list(options)
        # self.title = title
        self.value = value

        self.selected_index = next(
            (
                index
                for index, (_, option_value) in enumerate(self.options)
                if option_value == value
            ),
            None,
        )

        # super().__init__(title=title,**kwargs)

    @classmethod
    def open(
        cls,
        app: App,
        options: Iterable[tuple[str, Any]],
        value: Any = None,
        *,
        callback: Callable[Any] | None = None,
        **kwargs: Any,
    ) -> None:
        """Open the directory browser screen."""

        app.push_screen(
            cls(
                options=options,
                value=value,
                **kwargs,
            ),
            callback=callback,
        )

    # def on_mount(self) -> None:
    #     try:
    #         self.query_one("#modal-dialog", Vertical).border_title = self.dialog_title
    #     except Exception:
    #         pass

    def compose(self) -> ComposeResult:
        with ModalDialog():
            yield ListView(
                *[
                    SelectOption(
                        label,
                        selected=index == self.selected_index,
                        id=f"option-{index}",
                    )
                    for index, (label, _) in enumerate(self.options)
                ],
                id="options",
                classes="select-options",
                initial_index=self.selected_index,
            )

    # def on_click(self, event: Click) -> None:
    #     if event.widget is self:
    #         self.screen.dismiss()

    def on_list_view_selected(
        self,
        event: ListView.Selected,
    ) -> None:
        index = int(event.item.id.removeprefix("option-"))
        self.dismiss(self.options[index][1])

    def key_escape(self) -> None:
        self.dismiss(None)
