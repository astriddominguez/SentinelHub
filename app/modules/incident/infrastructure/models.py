from uuid import UUID

from sqlalchemy import UUID as SQUID
from sqlalchemy import CheckConstraint, ForeignKey, String, Text, text
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column

from app.core.settings import settings
from app.modules.incident.domain.enums import IncidentStatus
from app.modules.shared.infrastructure.models import BaseModel


class IncidentModel(BaseModel):
    __tablename__ = f"{settings.APPLICATION_TABLE_PREFIX}_incidents"
    __table_args__ = (
        CheckConstraint("length(title) >= 3", name="check_incident_title_min_length"),
        CheckConstraint("length(title) <= 255", name="check_incident_title_max_length"),
        CheckConstraint(
            "description IS NULL OR length(description) <= 10000",
            name="check_incident_description_max_length",
        ),
    )

    title: Mapped[str] = mapped_column(
        String(255),
        name="title",
        comment="Short title of the incident",
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        name="description",
        comment="Detailed description of the incident",
        nullable=True,
    )

    status: Mapped[IncidentStatus] = mapped_column(
        SQLEnum(
            IncidentStatus,
            name="incident_status_enum",
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        name="status",
        comment="Status of the incident",
        default=IncidentStatus.OPEN,
        server_default=text("'open'"),
        nullable=False,
    )

    created_by: Mapped[UUID] = mapped_column(
        SQUID(as_uuid=True),
        ForeignKey(
            f"{settings.APPLICATION_TABLE_PREFIX}_users.id", ondelete="RESTRICT"
        ),
        name="created_by",
        comment="User who created the incident",
        nullable=False,
    )

    def __repr__(self) -> str:
        return (
            f"<IncidentModel(id={self.id}, title={self.title!r}, "
            f"status={self.status.value!r})>"
        )
