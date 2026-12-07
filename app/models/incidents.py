from __future__ import annotations

import enum
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from app.models.users import User

from app.models.base import Base


class IncidentStatus(str, enum.Enum):
    OPEN = "open"
    CLOSED = "closed"


class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    status: Mapped[IncidentStatus] = mapped_column(
        Enum(
            IncidentStatus,
            name="incident_status_enum",
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        default=IncidentStatus.OPEN,
        server_default=text("'open'"),
        nullable=False,
    )

    created_by: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    creator: Mapped[User] = relationship(
        back_populates="created_incidents",
    )

    __table_args__ = (
        CheckConstraint(
            "length(title) >= 3",
            name="check_incident_title_min_length",
        ),
        CheckConstraint(
            "length(title) <= 255",
            name="check_incident_title_max_length",
        ),
        CheckConstraint(
            "description IS NULL OR length(description) <= 10000",
            name="check_incident_description_max_length",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<Incident(id={self.id}, title={self.title!r}, "
            f"status={self.status.value!r})>"
        )
