from enum import Enum


class ServerStatus(str, Enum):
    PENDING = "Pending"
    ON = "On"
    OFF = "Off"
