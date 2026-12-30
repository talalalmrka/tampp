from __future__ import annotations

import os
import platform
import re
import shutil
import subprocess
import webbrowser
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from textual.app import App
from textual.css.query import (
    DOMQuery,
    InvalidQueryFormat,
    NoMatches,
    WrongType,
)
from textual.dom import DOMNode
from textual.widget import Widget


def str_title(value: str) -> str:
    """Convert an identifier slug into a human-readable title."""
    return value.replace("-", " ").replace("_", " ").strip().title()


def get_os() -> str:
    return platform.system()


def open_url(url: str) -> bool:
    """Open a URL in the system's external browser."""

    url = url.strip()

    if not url:
        return False

    parsed = urlparse(url)

    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(f"Invalid URL: {url}")

    # Termux
    termux_opener = shutil.which("termux-open-url")
    if termux_opener:
        try:
            subprocess.Popen([termux_opener, url])
            return True
        except OSError:
            pass
    # if os.environ.get("TERMUX_VERSION") or (
    #     "com.termux" in os.environ.get("PREFIX", "")
    # ):
    #     opener = shutil.which("termux-open-url")

    #     if opener:
    #         try:
    #             subprocess.Popen([opener, url])
    #             return True
    #         except OSError:
    #             pass

    # Standard browser handler
    try:
        if webbrowser.open(url, new=2):
            return True
    except webbrowser.Error:
        pass

    # Native fallback
    system = platform.system()

    commands = {
        "Darwin": ["open", url],
        "Windows": ["cmd", "/c", "start", "", url],
        "Linux": ["xdg-open", url],
    }

    command = commands.get(system)

    if command and shutil.which(command[0]):
        try:
            subprocess.Popen(
                command,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
        except OSError:
            pass

    # Linux fallback
    if system == "Linux":
        gio = shutil.which("gio")

        if gio:
            try:
                subprocess.Popen(
                    [gio, "open", url],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return True
            except OSError:
                pass

    return False


def open_path(path: str | Path) -> bool:
    """Open a directory in the system's default file manager."""

    directory = Path(path).expanduser().resolve()

    if not directory.exists() or not directory.is_dir():
        return False

    system = platform.system()

    # Windows
    if system == "Windows":
        try:
            os.startfile(directory)
            return True
        except OSError:
            return False

    # macOS
    if system == "Darwin":
        opener = shutil.which("open")

        if opener:
            try:
                subprocess.Popen([opener, str(directory)])
                return True
            except OSError:
                pass

        return False

    # Termux / Android
    termux_opener = shutil.which("termux-open")

    if termux_opener:
        try:
            subprocess.Popen([termux_opener, str(directory)])
            return True
        except OSError:
            pass

    # Linux / Debian / proot
    for command in ("xdg-open", "gio"):
        opener = shutil.which(command)

        if not opener:
            continue

        args = (
            [opener, str(directory)]
            if command == "xdg-open"
            else [opener, "open", str(directory)]
        )

        try:
            subprocess.Popen(
                args,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
        except OSError:
            continue

    return False


def css_classes(*args: Any) -> str:
    """Compile unique CSS classes from strings, sequences, and conditional mappings."""
    result: list[str] = []
    seen: set[str] = set()

    def add(value: Any) -> None:
        if isinstance(value, str):
            for cls in value.split():
                if cls not in seen:
                    seen.add(cls)
                    result.append(cls)

        elif isinstance(value, dict):
            for key, condition in value.items():
                if isinstance(key, int):
                    add(condition)
                elif condition:
                    add(key)

        elif isinstance(value, (list, tuple, set)):
            for item in value:
                add(item)

    for arg in args:
        add(arg)

    return " ".join(result)


def str_slug(text: str, sep: str = "-") -> str:
    """Convert text into a lowercase, Unicode-friendly slug."""
    text = text.strip().lower()
    text = re.sub(r"[\W_]+", lambda _: sep, text)

    if sep:
        while text.startswith(sep):
            text = text[len(sep) :]

        while text.endswith(sep):
            text = text[: -len(sep)]

    return text


def query_selector(
    node: DOMNode,
    selector: str | type[Widget],
) -> DOMQuery[Widget] | None:
    """Return matching widgets, or None for an invalid or empty query."""
    try:
        matches = node.query(selector)
        return matches if matches else None
    except InvalidQueryFormat:
        return None


def query_selector_one(
    node: DOMNode,
    selector: str | type[Widget],
    expect_type: type[Widget] | None = None,
) -> Widget | None:
    """Return the first matching widget, or None on query errors."""
    try:
        return node.query_one(selector, expect_type)
    except (InvalidQueryFormat, NoMatches, WrongType):
        return None


def edit_file(app: App, path: str | Path) -> None:
    """Open a file in Cursor, VS Code, or the built-in editor."""

    path = Path(path).expanduser().resolve()

    if not path.is_file():
        app.notify(
            f"Cannot edit: '{path}' is not a file.",
            title="Invalid File",
            severity="warning",
        )
        return

    for editor in ("cursor", "code"):
        executable = shutil.which(editor)

        if executable:
            try:
                subprocess.Popen(
                    [executable, "--reuse-window", str(path)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                return
            except OSError:
                continue
    from tampp.screens.code_editor_screen import CodeEditorScreen

    CodeEditorScreen.open(app, path=path)
