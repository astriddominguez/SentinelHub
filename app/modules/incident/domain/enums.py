from enum import Enum


class IncidentStatus(str, Enum):
    OPEN = "open"
    CLOSED = "closed"
