
from __future__ import annotations

import os
import shutil
import subprocess
import sys


def copy_to_clipboard(text: str) -> bool:
    """Copy text to the system clipboard across platforms."""

    if not isinstance(text, str):
        text = str(text)

    if not text:
        return False

    commands: list[list[str]] = []

    if sys.platform == "darwin":
        commands = [
            ["pbcopy"],
        ]

    elif sys.platform == "win32":
        commands = [
            ["clip"],
        ]

    elif sys.platform.startswith("linux"):
        # Termux
        commands.extend([
            ["termux-clipboard-set"],
        ])

        # Wayland
        commands.extend([
            ["wl-copy"],
        ])

        # X11
        commands.extend([
            ["xclip", "-selection", "clipboard"],
            ["xsel", "--clipboard", "--input"],
        ])

        # WSL
        commands.extend([
            ["clip.exe"],
        ])

    # Try available system clipboard commands.
    for command in commands:
        executable = shutil.which(command[0])

        if not executable:
            continue

        command[0] = executable

        try:
            subprocess.run(
                command,
                input=text,
                text=True,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
            )
            return True

        except (OSError, subprocess.SubprocessError):
            continue

    # Try pyperclip.
    try:
        import pyperclip

        pyperclip.copy(text)
        return True

    except Exception:
        pass

    # Try tkinter as a fallback.
    try:
        import tkinter as tk

        root = tk.Tk()
        root.withdraw()

        try:
            root.clipboard_clear()
            root.clipboard_append(text)
            root.update()
            return True
        finally:
            root.destroy()

    except Exception:
        pass

    return False
