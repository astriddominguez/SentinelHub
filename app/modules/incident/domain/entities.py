from dataclasses import dataclass, field
from uuid import UUID

from app.modules.incident.domain.enums import IncidentStatus
from app.modules.shared.domain.entities import (
    BaseEntity,
    DomainErrors,
    PaginatedList,
)

# Same limits as the 'incidents' table (String(255) + CheckConstraints)
TITLE_MIN_LENGTH = 3
TITLE_MAX_LENGTH = 255
DESCRIPTION_MAX_LENGTH = 10000


@dataclass(kw_only=True, slots=True)
class Incident(BaseEntity):
    # id, created_at and updated_at come from BaseEntity: PostgreSQL fills them
    title: str
    description: str | None = None
    status: IncidentStatus = IncidentStatus.OPEN
    created_by: UUID

    def __post_init__(self) -> None:
        errors: list[str] = []

        self.title = self.title.strip()
        if len(self.title) < TITLE_MIN_LENGTH:
            errors.append(f"Title must be at least {TITLE_MIN_LENGTH} characters long.")
        elif len(self.title) > TITLE_MAX_LENGTH:
            errors.append(f"Title must not exceed {TITLE_MAX_LENGTH} characters.")

        if self.description is not None:
            # An empty description is the same as no description
            self.description = self.description.strip() or None
        if (
            self.description is not None
            and len(self.description) > DESCRIPTION_MAX_LENGTH
        ):
            errors.append(
                f"Description must not exceed {DESCRIPTION_MAX_LENGTH} characters."
            )

        if not isinstance(self.status, IncidentStatus):
            errors.append("Status must be a valid incident status.")

        if not isinstance(self.created_by, UUID):
            errors.append("Created by must be a valid UUID.")

        if self.created_at is not None and self.created_at.tzinfo is None:
            errors.append("Created at must contain a time zone.")

        if self.updated_at is not None and self.updated_at.tzinfo is None:
            errors.append("Updated at must contain a time zone.")

        if errors:
            raise DomainErrors(errors)


@dataclass(kw_only=True, slots=True)
class IncidentList(PaginatedList):
    items: list[Incident] = field(default_factory=list)
