from enum import Enum


class EventType(str, Enum):
    LOGIN_FAILED = "login_failed"
    LOGIN_SUCCESS = "login_success"
    PERMISSION_CHANGED = "permission_changed"
    FILE_ACCESS = "file_access"
    PASSWORD_RESET = "password_reset"
