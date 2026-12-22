from enum import Enum


class AlertSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AlertStatus(str, Enum):
    NEW = "new"
    IN_REVIEW = "in_review"
    RESOLVED = "resolved"
    FALSE_POSITIVE = "false_positive"


# Statuses in which an alert is still being handled: a new detection for the
# same rule and subject must not create another alert while one is open.
OPEN_ALERT_STATUSES = (AlertStatus.NEW, AlertStatus.IN_REVIEW)
