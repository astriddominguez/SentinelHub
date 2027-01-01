from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID

from app.modules.audit.domain.enums import AuditAction, AuditEntity
from app.modules.shared.domain.entities import DomainErrors, PaginatedList

# Same limit as the 'audit_logs' table (String(36) + CheckConstraint)
ENTITY_ID_MAX_LENGTH = 36


@dataclass(kw_only=True, slots=True, frozen=True)
class AuditLog:
    """
    One entry of the audit log: who did what to which entity, and the value
    before and after.

    It doesn't inherit from BaseEntity: an entry is never modified or deleted,
    so it has no updated_at or is_active (like AuditLogModel, which inherits
    from Base). frozen=True makes that a rule of the domain too: once created,
    no field can change.
    """

    # id and created_at are filled by PostgreSQL
    id: UUID | None = None
    # None when the action was not made by a user (or the user was deleted)
    user_id: UUID | None = None
    action: AuditAction
    entity: AuditEntity
    entity_id: str
    old_value: Any | None = None
    new_value: Any | None = None
    created_at: datetime | None = None

    def __post_init__(self) -> None:
        errors: list[str] = []

        # Dataclasses don't convert types: a plain string would be accepted
        # and could hold a typo, so the enums are checked here.
        if not isinstance(self.action, AuditAction):
            errors.append("Action must be a valid audit action.")

        if not isinstance(self.entity, AuditEntity):
            errors.append("Entity must be a valid audit entity.")

        if not self.entity_id.strip():
            errors.append("Entity ID can't be empty.")
        elif len(self.entity_id) > ENTITY_ID_MAX_LENGTH:
            errors.append(
                f"Entity ID must not exceed {ENTITY_ID_MAX_LENGTH} characters."
            )

        if self.user_id is not None and not isinstance(self.user_id, UUID):
            errors.append("User ID must be a valid UUID.")

        if self.created_at is not None and self.created_at.tzinfo is None:
            errors.append("Created at must contain a time zone.")

        if errors:
            raise DomainErrors(errors)


@dataclass(kw_only=True, slots=True)
class AuditLogList(PaginatedList):
    items: list[AuditLog] = field(default_factory=list)
