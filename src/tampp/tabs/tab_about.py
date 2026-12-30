from pathlib import Path

from textual.app import ComposeResult
from textual.widgets import MarkdownViewer, TabPane

from tampp.widgets import BaseTabPane


class TabAbout(BaseTabPane):
    """About tab displaying the project README."""

    def compose(self) -> ComposeResult:
        readme_path = Path(__file__).resolve().parents[3] / "README.md"

        if readme_path.is_file():
            markdown = readme_path.read_text(encoding="utf-8")
        else:
            markdown = "# README not found\n\nProject README.md could not be located."

        yield MarkdownViewer(
            markdown,
            show_table_of_contents=True,
            id="about-readme",
        )
