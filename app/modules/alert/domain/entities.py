from dataclasses import dataclass, field
from uuid import UUID

from app.modules.alert.domain.enums import (
    OPEN_ALERT_STATUSES,
    AlertSeverity,
    AlertStatus,
)
from app.modules.shared.domain.entities import (
    BaseEntity,
    DomainError,
    DomainErrors,
    PaginatedList,
)

# Same limits as the 'alerts' table (String(255) + CheckConstraints)
RULE_MIN_LENGTH = 5
TEXT_MAX_LENGTH = 255

# Allowed status changes: new → in_review → resolved | false_positive.
# Resolved and false positive are final: no change leaves them. A status is
# never a target of itself, so "changing" to the current status is rejected.
ALERT_STATUS_TRANSITIONS: dict[AlertStatus, frozenset[AlertStatus]] = {
    AlertStatus.NEW: frozenset({AlertStatus.IN_REVIEW}),
    AlertStatus.IN_REVIEW: frozenset(
        {AlertStatus.RESOLVED, AlertStatus.FALSE_POSITIVE}
    ),
    AlertStatus.RESOLVED: frozenset(),
    AlertStatus.FALSE_POSITIVE: frozenset(),
}


class InvalidAlertStatusTransition(DomainError):
    """
    A status change not allowed by ALERT_STATUS_TRANSITIONS. Its own class, not
    DomainErrors, so the application can answer 409 instead of 400.
    """

    def __init__(self, current: AlertStatus, new: AlertStatus) -> None:
        super().__init__(
            f"Alert status can't change from '{current.value}' to '{new.value}'."
        )
        self.current = current
        self.new = new


class InvalidAlertAssignment(DomainError):
    """
    An assignment the alert doesn't allow: the alert is closed, or it is
    already assigned to that analyst. Its own class, not DomainErrors, so the
    application can answer 409 (it conflicts with the state of the alert)
    instead of 400.
    """

    def __init__(self, message: str) -> None:
        super().__init__(message)


class InvalidAlertGrouping(DomainError):
    """
    The alert already belongs to an incident. Its own class, not DomainErrors,
    so the application can answer 409 (it conflicts with the state of the
    alert) instead of 400.
    """

    def __init__(self, message: str) -> None:
        super().__init__(message)


@dataclass(kw_only=True, slots=True)
class Alert(BaseEntity):
    # id, created_at and updated_at come from BaseEntity: PostgreSQL fills them
    rule: str
    severity: AlertSeverity
    status: AlertStatus = AlertStatus.NEW
    # Affected user or IP address; the rule that creates the alert decides which
    subject: str
    event_ids: list[UUID] = field(default_factory=list)
    assigned_to: UUID | None = None
    incident_id: UUID | None = None

    def __post_init__(self) -> None:
        errors: list[str] = []

        self.rule = self.rule.strip()
        if len(self.rule) < RULE_MIN_LENGTH:
            errors.append(f"Rule must be at least {RULE_MIN_LENGTH} characters long.")
        elif len(self.rule) > TEXT_MAX_LENGTH:
            errors.append(f"Rule must not exceed {TEXT_MAX_LENGTH} characters.")

        self.subject = self.subject.strip()
        if not self.subject:
            errors.append("Subject can't be empty.")
        elif len(self.subject) > TEXT_MAX_LENGTH:
            errors.append(f"Subject must not exceed {TEXT_MAX_LENGTH} characters.")

        if not all(isinstance(event_id, UUID) for event_id in self.event_ids):
            errors.append("Event IDs must be valid UUIDs.")
        elif len(self.event_ids) != len(set(self.event_ids)):
            errors.append("Event IDs can't contain duplicates.")

        if self.assigned_to is not None and not isinstance(self.assigned_to, UUID):
            errors.append("Assigned to must be a valid UUID.")

        if self.incident_id is not None and not isinstance(self.incident_id, UUID):
            errors.append("Incident ID must be a valid UUID.")

        if self.created_at is not None and self.created_at.tzinfo is None:
            errors.append("Created at must contain a time zone.")

        if self.updated_at is not None and self.updated_at.tzinfo is None:
            errors.append("Updated at must contain a time zone.")

        if errors:
            raise DomainErrors(errors)

    def change_status(self, new_status: AlertStatus) -> None:
        """
        Move the alert to new_status, or raise InvalidAlertStatusTransition
        without changing anything if the flow doesn't allow it.
        """
        if new_status not in ALERT_STATUS_TRANSITIONS[self.status]:
            raise InvalidAlertStatusTransition(current=self.status, new=new_status)
        self.status = new_status

    def assign(self, analyst_id: UUID) -> None:
        """
        Assign the alert to analyst_id, or raise without changing anything.

        Whether the user exists and is an analyst can't be checked here (it
        needs the database): the use case checks it before calling this.
        """
        if not isinstance(analyst_id, UUID):
            raise DomainErrors(["Assigned to must be a valid UUID."])

        if self.status not in OPEN_ALERT_STATUSES:
            raise InvalidAlertAssignment(
                f"Alert can't be assigned because it is '{self.status.value}'."
            )

        # Like change_status: assigning the same analyst again is not a change,
        # and would leave an empty entry in the audit log.
        if analyst_id == self.assigned_to:
            raise InvalidAlertAssignment(
                f"Alert is already assigned to '{analyst_id}'."
            )

        self.assigned_to = analyst_id

    def attach_to_incident(self, incident_id: UUID) -> None:
        """
        Group the alert into incident_id, or raise without changing anything.
        An alert belongs to one incident at most: moving it to another one is
        not allowed, so no incident loses an alert by mistake.
        """
        if not isinstance(incident_id, UUID):
            raise DomainErrors(["Incident ID must be a valid UUID."])

        if self.incident_id is not None:
            raise InvalidAlertGrouping(
                f"Alert already belongs to incident '{self.incident_id}'."
            )

        self.incident_id = incident_id


@dataclass(kw_only=True, slots=True)
class AlertList(PaginatedList):
    items: list[Alert] = field(default_factory=list)
