from uuid import UUID

from sqlalchemy import UUID as SQUID
from sqlalchemy import CheckConstraint, ForeignKey, Index, String, text
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.core.settings import settings
from app.modules.alert.domain.enums import AlertSeverity, AlertStatus
from app.modules.shared.infrastructure.models import BaseModel


class AlertModel(BaseModel):
    __tablename__ = f"{settings.APPLICATION_TABLE_PREFIX}_alerts"
    __table_args__ = (
        CheckConstraint("length(rule) >= 5", name="check_alert_rule_min_length"),
        CheckConstraint("length(subject) >= 1", name="check_alert_subject_min_length"),
        Index("ix_alerts_status_severity", "status", "severity"),
        Index("ix_alerts_created_at", "created_at"),
    )

    rule: Mapped[str] = mapped_column(
        String(255),
        name="rule",
        comment="Detection rule that generated the alert",
        nullable=False,
    )

    severity: Mapped[AlertSeverity] = mapped_column(
        SQLEnum(
            AlertSeverity,
            name="alert_severity_enum",
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        name="severity",
        comment="Severity of the alert",
        default=AlertSeverity.LOW,
        server_default=text("'low'"),
        nullable=False,
    )

    status: Mapped[AlertStatus] = mapped_column(
        SQLEnum(
            AlertStatus,
            name="alert_status_enum",
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        name="status",
        comment="Review status of the alert",
        default=AlertStatus.NEW,
        server_default=text("'new'"),
        nullable=False,
    )

    subject: Mapped[str] = mapped_column(
        String(255),
        name="subject",
        comment="Affected user, IP address or entity",
        nullable=False,
    )

    event_ids: Mapped[list[UUID]] = mapped_column(
        ARRAY(SQUID(as_uuid=True)),
        name="event_ids",
        comment="References to the MongoDB events (UUID) that triggered the alert",
        default=list,
        server_default=text("'{}'"),
        nullable=False,
    )

    # Cross-module references are plain foreign keys: no ORM relationship, so the
    # alert module does not depend on the user or incident infrastructure.
    assigned_to: Mapped[UUID | None] = mapped_column(
        SQUID(as_uuid=True),
        ForeignKey(
            f"{settings.APPLICATION_TABLE_PREFIX}_users.id", ondelete="SET NULL"
        ),
        name="assigned_to",
        comment="Analyst assigned to the alert",
        nullable=True,
    )

    incident_id: Mapped[UUID | None] = mapped_column(
        SQUID(as_uuid=True),
        ForeignKey(
            f"{settings.APPLICATION_TABLE_PREFIX}_incidents.id", ondelete="SET NULL"
        ),
        name="incident_id",
        comment="Incident the alert is grouped into",
        nullable=True,
    )

    def __repr__(self) -> str:
        return (
            f"<AlertModel(id={self.id}, rule={self.rule!r}, "
            f"severity={self.severity.value!r}, "
            f"status={self.status.value!r})>"
        )
