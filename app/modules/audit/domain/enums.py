from enum import Enum


class AuditEntity(str, Enum):
    # Type of the entity that was changed
    ALERT = "alert"
    INCIDENT = "incident"


class AuditAction(str, Enum):
    # What was done, as "<entity>.<action>"
    ALERT_STATUS_CHANGED = "alert.status_changed"
    ALERT_ASSIGNED = "alert.assigned"
    INCIDENT_CREATED = "incident.created"
