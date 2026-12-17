from dataclasses import dataclass
from uuid import UUID

from app.modules.alert.domain.enums import AlertSeverity
from app.modules.events.domain.entities import Event
from app.modules.shared.domain.entities import DomainErrors


@dataclass(frozen=True, kw_only=True, slots=True)
class Detection:
    """What a detection rule returns when it fires."""

    rule: str
    severity: AlertSeverity
    subject: str
    event_ids: tuple[UUID, ...]

    def __post_init__(self) -> None:
        # frozen=True: the fields can only be checked here, not modified
        errors: list[str] = []

        if not self.rule.strip():
            errors.append("Rule can't be empty.")

        if not self.subject.strip():
            errors.append("Subject can't be empty.")

        if not all(isinstance(event_id, UUID) for event_id in self.event_ids):
            errors.append("Event IDs must be valid UUIDs.")
        elif len(self.event_ids) != len(set(self.event_ids)):
            errors.append("Event IDs can't contain duplicates.")

        if errors:
            raise DomainErrors(errors)


@dataclass(frozen=True, kw_only=True, slots=True)
class DetectionContext:
    """Data a detection rule needs, gathered by the use case beforehand."""

    event: Event
    # Failed logins of event.user in the brute force window (from Redis)
    failed_login_count: int = 0
    # None when it is not known yet (for example, a new user)
    usual_country: str | None = None

    def __post_init__(self) -> None:
        errors: list[str] = []

        if self.failed_login_count < 0:
            errors.append("Failed login count can't be negative.")

        if self.usual_country is not None and not (
            len(self.usual_country) == 2 and self.usual_country.isalpha()
        ):
            errors.append("Usual country must be a 2-letter code.")

        if errors:
            raise DomainErrors(errors)
