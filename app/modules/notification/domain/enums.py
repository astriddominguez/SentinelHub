from enum import Enum


class NotificationType(str, Enum):
    SYSTEM_ALERT = "system_alert"


class NotificationSortField(str, Enum):
    CREATED_AT = "created_at"
    IS_READ = "is_read"
