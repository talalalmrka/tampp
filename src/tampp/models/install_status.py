from enum import Enum


class InstallStatus(str, Enum):
    """Installation lifecycle statuses."""

    IDLE = "Idle"
    DOWNLOADING = "Downloading"
    EXTRACTING = "Extracting"
    INSTALLING = "Installing"
    UNINSTALLING = "Uninstalling"
    INSTALLED = "Installed"
    CANCELLED = "Cancelled"
    FAILED = "Failed"
