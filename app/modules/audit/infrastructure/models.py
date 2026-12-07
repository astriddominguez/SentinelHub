from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import UUID as SQUID
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.settings import settings
from app.modules.shared.application.utils import APP_TIMEZONE
from app.modules.shared.infrastructure.models import Base


class AuditLogModel(Base):
    # The audit log is append-only: it inherits from Base instead of BaseModel
    # because it has no updated_at or is_active (entries are never modified).
    __tablename__ = f"{settings.APPLICATION_TABLE_PREFIX}_audit_logs"
    __table_args__ = (
        CheckConstraint(
            "length(action) >= 3", name="check_audit_log_action_min_length"
        ),
        CheckConstraint(
            "length(entity) >= 1", name="check_audit_log_entity_min_length"
        ),
        CheckConstraint(
            "length(entity_id) >= 1", name="check_audit_log_entity_id_min_length"
        ),
        Index("ix_audit_logs_entity_entity_id", "entity", "entity_id"),
        Index("ix_audit_logs_created_at", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(
        SQUID(as_uuid=True),
        name="id",
        comment="Unique identifier of the audit entry",
        primary_key=True,
        server_default=func.gen_random_uuid(),
    )

    user_id: Mapped[UUID | None] = mapped_column(
        SQUID(as_uuid=True),
        ForeignKey(
            f"{settings.APPLICATION_TABLE_PREFIX}_users.id", ondelete="SET NULL"
        ),
        name="user_id",
        comment="User who performed the action",
        nullable=True,
    )

    action: Mapped[str] = mapped_column(
        String(255),
        name="action",
        comment="Performed action, e.g. alert.status_changed",
        nullable=False,
    )

    entity: Mapped[str] = mapped_column(
        String(100),
        name="entity",
        comment="Type of the modified entity",
        nullable=False,
    )

    entity_id: Mapped[str] = mapped_column(
        String(36),
        name="entity_id",
        comment="Identifier of the modified entity",
        nullable=False,
    )

    old_value: Mapped[Any | None] = mapped_column(
        JSONB,
        name="old_value",
        comment="Value before the change",
        nullable=True,
    )

    new_value: Mapped[Any | None] = mapped_column(
        JSONB,
        name="new_value",
        comment="Value after the change",
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        name="created_at",
        comment="Timestamp when the action happened",
        default=lambda: datetime.now(APP_TIMEZONE),
        server_default=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:
        return (
            f"<AuditLogModel(id={self.id}, action={self.action!r}, "
            f"entity={self.entity!r}, entity_id={self.entity_id!r})>"
        )
