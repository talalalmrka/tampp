from __future__ import annotations

import os

from pathlib import Path
from typing import Optional

from tampp.utils import get_os, php_ini_path


# =============================================================
# PHP defaults
# =============================================================


def get_default_document_root() -> str:
    """Return the default PHP document root."""

    env_document_root = os.getenv("PHP_DOCUMENT_ROOT")

    if env_document_root:
        return str(Path(env_document_root).expanduser())

    system = get_os()

    if system == "Linux":
        return "/shared"

    if system == "Darwin":
        return str(Path.home() / "Desktop" / "laravel-projects")

    return str(Path.home())


def get_default_dashboard_path() -> str:
    """Return the default dashboard directory."""

    return str(Path(get_default_document_root()) / "dashboard")


def get_default_router_path(
    config_dir: Optional[Path] = None,
) -> str:
    """Return the managed PHP router path."""

    if config_dir is None:
        from tampp.config.settings import settings

        config_dir = settings.CONFIG_DIR

    return str(Path(config_dir) / "php" / "router.php")


# =============================================================
# Application defaults
# =============================================================


def get_default_settings(
    config_dir: Optional[Path] = None,
) -> dict:
    """Build default application settings."""

    document_root = get_default_document_root()

    dashboard_path = Path(document_root) / "dashboard"

    ini_path = str(php_ini_path())

    router_path = get_default_router_path(
        config_dir=config_dir,
    )

    return {
        "php": {
            "host": os.getenv(
                "PHP_HOST",
                "0.0.0.0",
            ),
            "port": int(os.getenv("PHP_PORT", "8000")),
            "document_root": document_root,
            "dashboard_path": str(dashboard_path),
            "ini": ini_path,
            "router": router_path,
            "auto_start": False,
        },
        "mariadb": {
            "host": os.getenv(
                "MARIADB_HOST",
                "127.0.0.1",
            ),
            "port": int(os.getenv("MARIADB_PORT", "3306")),
            "auto_start": False,
        },
        "general": {
            "theme": "textual-dark",
            "confirm_before_stop": True,
            "show_notifications": True,
            "startup_tab": "tab-log",
        },
    }
