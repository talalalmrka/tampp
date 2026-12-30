from __future__ import annotations

import json
import os
import re
import sys
import tempfile

from copy import deepcopy
from importlib import metadata
from pathlib import Path
from typing import Any, Optional


class SettingsManager:
    """Manage application metadata, configuration paths and settings."""

    # =========================================================
    # Initialization
    # =========================================================

    def __init__(
        self,
        file_path: Optional[Path] = None,
    ) -> None:
        self._app_name = self.get_app_name()

        self._file_path = Path(file_path or self.get_config_dir()).expanduser()

        if self._file_path.suffix.lower() != ".json":
            self._file_path = self._file_path / "settings.json"

        self._defaults = self._load_defaults()
        self._data = deepcopy(self._defaults)

        self.load()

    # =========================================================
    # Application metadata
    # =========================================================

    @staticmethod
    def get_app_name() -> str:
        """Get application name from pyproject.toml."""

        for parent in Path(__file__).resolve().parents:
            pyproject = parent / "pyproject.toml"

            if not pyproject.is_file():
                continue

            try:
                import tomllib

                with pyproject.open("rb") as file:
                    data = tomllib.load(file)

                name = data.get("project", {}).get("name") or data.get("tool", {}).get(
                    "poetry", {}
                ).get("name")

                if name:
                    return str(name).strip().lower().replace("_", "-")

            except ImportError:
                pass

            except (OSError, ValueError):
                continue

            # Fallback for Python versions without tomllib.
            try:
                content = pyproject.read_text(encoding="utf-8")

                for section in ("project", "tool.poetry"):
                    section_match = re.search(
                        rf"(?ms)^\[{re.escape(section)}\]\s*\n(.*?)(?=^\[|\Z)",
                        content,
                    )

                    if not section_match:
                        continue

                    name_match = re.search(
                        r'(?m)^name\s*=\s*["\']([^"\']+)["\']',
                        section_match.group(1),
                    )

                    if name_match:
                        return name_match.group(1).strip().lower().replace("_", "-")

            except OSError:
                continue

        # Fallback to installed package metadata.
        try:
            distribution = metadata.distribution("tampp")
            return distribution.metadata["Name"].lower().replace("_", "-")

        except metadata.PackageNotFoundError:
            pass

        return "tampp"

    @property
    def APP_NAME(self) -> str:
        """Return application name."""
        return self._app_name

    # =========================================================
    # Platform detection
    # =========================================================

    @staticmethod
    def is_debian() -> bool:
        """Check whether the current Linux distribution is Debian."""

        if not sys.platform.startswith("linux"):
            return False

        os_release = Path("/etc/os-release")

        if not os_release.is_file():
            return False

        try:
            for line in os_release.read_text(encoding="utf-8").splitlines():
                if line.startswith("ID="):
                    distro_id = line.partition("=")[2].strip().strip('"').strip("'")

                    return distro_id.lower() == "debian"

        except OSError:
            pass

        return False

    @staticmethod
    def is_windows() -> bool:
        """Check whether the current platform is Windows."""
        return os.name == "nt"

    @staticmethod
    def is_macos() -> bool:
        """Check whether the current platform is macOS."""
        return sys.platform == "darwin"

    @staticmethod
    def is_linux() -> bool:
        """Check whether the current platform is Linux."""
        return sys.platform.startswith("linux")

    # =========================================================
    # Configuration paths
    # =========================================================

    @classmethod
    def get_config_dir(cls) -> Path:
        """Return the application configuration directory."""

        app_name = cls.get_app_name()

        # Explicit configuration directory override.
        override = os.getenv("TAMPP_CONFIG_DIR")

        if override:
            return Path(override).expanduser()

        # macOS.
        if cls.is_macos():
            return Path.home() / "Library" / "Application Support" / app_name

        # Windows.
        if cls.is_windows():
            app_data = os.getenv("APPDATA")

            if app_data:
                return Path(app_data).expanduser() / app_name

            return Path.home() / "AppData" / "Roaming" / app_name

        # Debian.
        if cls.is_debian():
            return Path("/shared/.config") / app_name

        # Other Linux distributions.
        config_home = os.getenv("XDG_CONFIG_HOME")

        if config_home:
            return Path(config_home).expanduser() / app_name

        return Path.home() / ".config" / app_name

    @property
    def config_dir(self) -> Path:
        """Return configuration directory."""
        return self._file_path.parent

    @property
    def config_path(self) -> Path:
        """Return settings file path."""
        return self._file_path

    @property
    def CONFIG_DIR(self) -> Path:
        """Compatibility property for existing application code."""
        return self.config_dir

    @property
    def settings_file(self) -> Path:
        """Compatibility property for existing application code."""
        return self._file_path

    # =========================================================
    # Helpers
    # =========================================================

    @staticmethod
    def deep_merge(base: dict, override: dict) -> dict:
        """Recursively merge dictionaries without modifying inputs."""

        result = deepcopy(base)

        for key, value in override.items():
            if (
                key in result
                and isinstance(result[key], dict)
                and isinstance(value, dict)
            ):
                result[key] = SettingsManager.deep_merge(
                    result[key],
                    value,
                )
            else:
                result[key] = deepcopy(value)

        return result

    # =========================================================
    # Defaults
    # =========================================================

    def _load_defaults(self) -> dict:
        """Load application defaults."""

        from tampp.config.defaults import get_default_settings

        return get_default_settings(
            config_dir=self.config_dir,
        )

    @property
    def defaults(self) -> dict:
        """Return a copy of default settings."""
        return deepcopy(self._defaults)

    # =========================================================
    # Loading
    # =========================================================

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

            self._data = self.deep_merge(
                self._defaults,
                stored,
            )

        except (json.JSONDecodeError, OSError, ValueError):
            self._data = deepcopy(self._defaults)

    def reload(self) -> None:
        """Reload settings from disk."""
        self.load()

    # =========================================================
    # Get
    # =========================================================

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

    # =========================================================
    # Set
    # =========================================================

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

    # =========================================================
    # Store
    # =========================================================

    def store(self, values: dict) -> None:
        """Merge multiple settings into current data."""

        if not isinstance(values, dict):
            raise TypeError("Settings values must be a dictionary.")

        self._data = self.deep_merge(
            self._data,
            values,
        )

    # =========================================================
    # Saving
    # =========================================================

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

    # =========================================================
    # Reset
    # =========================================================

    def reset(self, save: bool = False) -> None:
        """Restore default settings."""

        self._data = deepcopy(self._defaults)

        if save:
            self.save()

    # =========================================================
    # Export
    # =========================================================

    def to_dict(self) -> dict:
        """Return a copy of all settings."""
        return deepcopy(self._data)


# =============================================================
# Shared settings instance
# =============================================================

settings = SettingsManager()
