"""Package exports."""

from .defaults import get_default_document_root
from .defaults import get_default_dashboard_path
from .defaults import get_default_router_path
from .defaults import get_default_settings
from .settings import SettingsManager
from .settings import settings

__all__ = [
    "get_default_document_root",
    "get_default_dashboard_path",
    "get_default_router_path",
    "get_default_settings",
    "SettingsManager",
    "settings",
]
