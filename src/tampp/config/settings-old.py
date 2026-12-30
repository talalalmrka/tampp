from __future__ import annotations

import json
import os
import sys
import tempfile

from copy import deepcopy
from pathlib import Path
from typing import Any, Optional


APP_NAME = "tampp"


# =============================================================
# Configuration paths
# =============================================================


def get_config_dir() -> Path:
    """Return the application configuration directory."""

    override = os.getenv("TAMPP_CONFIG_DIR")

    if override:
        return Path(override).expanduser()

    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_NAME

    if os.name == "nt":
        app_data = os.getenv("APPDATA")

        if app_data:
            return Path(app_data) / APP_NAME

        return Path.home() / "AppData" / "Roaming" / APP_NAME

    config_home = os.getenv("XDG_CONFIG_HOME")

    if config_home:
        return Path(config_home).expanduser() / APP_NAME

    return Path.home() / ".config" / APP_NAME


CONFIG_DIR = get_config_dir()
SETTINGS_FILE = CONFIG_DIR / "settings.json"


# =============================================================
# Helpers
# =============================================================


def deep_merge(base: dict, override: dict) -> dict:
    """Recursively merge dictionaries without modifying inputs."""

    result = deepcopy(base)

    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = deepcopy(value)

    return result


# =============================================================
# Settings manager
# =============================================================


class SettingsManager:
    """Manage application settings."""

    def __init__(
        self,
        file_path: Optional[Path] = None,
    ) -> None:
        self._file_path = Path(file_path or SETTINGS_FILE).expanduser()

        self._defaults = self._load_defaults()
        self._data = deepcopy(self._defaults)

        self.load()

    # ---------------------------------------------------------
    # Properties
    # ---------------------------------------------------------

    @property
    def config_path(self) -> Path:
        """Return settings file path."""
        return self._file_path

    @property
    def config_dir(self) -> Path:
        """Return configuration directory."""
        return self._file_path.parent

    @property
    def CONFIG_DIR(self) -> Path:
        """Compatibility property for existing application code."""
        return self.config_dir

    @property
    def SETTINGS_FILE(self) -> Path:
        """Compatibility property for existing application code."""
        return self._file_path

    @property
    def defaults(self) -> dict:
        """Return a copy of default settings."""
        return deepcopy(self._defaults)

    # ---------------------------------------------------------
    # Defaults
    # ---------------------------------------------------------

    def _load_defaults(self) -> dict:
        """Load application defaults."""
        from tampp.config.defaults import get_default_settings

        return get_default_settings(config_dir=self._file_path.parent)

    # ---------------------------------------------------------
    # Loading
    # ---------------------------------------------------------

    def load(self) -> None:
        """Load settings and merge them with defaults."""

        self._data = deepcopy(self._defaults)

        if not self._file_path.is_file():
            return

        try:
            with self._file_path.open(
                "r",
                encoding="utf-8",
            ) as file:
                stored = json.load(file)

            if not isinstance(stored, dict):
                raise ValueError("Settings must be a JSON object.")

            self._data = deep_merge(
                self._defaults,
                stored,
            )

        except (json.JSONDecodeError, OSError, ValueError):
            self._data = deepcopy(self._defaults)

    def reload(self) -> None:
        """Reload settings from disk."""
        self.load()

    # ---------------------------------------------------------
    # Get
    # ---------------------------------------------------------

    def get(
        self,
        key: str,
        default: Any = None,
    ) -> Any:
        """Get a setting using dot notation."""

        value = self._data

        for part in key.split("."):
            if not isinstance(value, dict) or part not in value:
                return default

            value = value[part]

        return value

    # ---------------------------------------------------------
    # Set
    # ---------------------------------------------------------

    def set(
        self,
        key: str,
        value: Any,
    ) -> None:
        """Set a setting using dot notation."""

        parts = key.split(".")

        if not all(parts):
            raise ValueError("Invalid setting key.")

        target = self._data

        for part in parts[:-1]:
            if part not in target or not isinstance(target[part], dict):
                target[part] = {}

            target = target[part]

        target[parts[-1]] = value

    def update(
        self,
        key: str,
        value: Any,
    ) -> None:
        """Set and immediately save a setting."""
        self.set(key, value)
        self.save()

    # ---------------------------------------------------------
    # Store
    # ---------------------------------------------------------

    def store(self, values: dict) -> None:
        """Merge multiple settings into current data."""

        if not isinstance(values, dict):
            raise TypeError("Settings values must be a dictionary.")

        self._data = deep_merge(
            self._data,
            values,
        )

    # ---------------------------------------------------------
    # Saving
    # ---------------------------------------------------------

    def save(self) -> None:
        """Save settings atomically."""

        self._file_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        content = json.dumps(
            self._data,
            indent=4,
            ensure_ascii=False,
        )

        temp_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self._file_path.parent,
                delete=False,
            ) as file:
                file.write(content)
                file.flush()
                os.fsync(file.fileno())

                temp_path = Path(file.name)

            os.replace(
                temp_path,
                self._file_path,
            )

        finally:
            if temp_path and temp_path.exists():
                temp_path.unlink()

    # ---------------------------------------------------------
    # Reset
    # ---------------------------------------------------------

    def reset(self, save: bool = False) -> None:
        """Restore default settings."""

        self._data = deepcopy(self._defaults)

        if save:
            self.save()

    # ---------------------------------------------------------
    # Export
    # ---------------------------------------------------------

    def to_dict(self) -> dict:
        """Return a copy of all settings."""
        return deepcopy(self._data)


# =============================================================
# Shared settings instance
# =============================================================

settings = SettingsManager()
