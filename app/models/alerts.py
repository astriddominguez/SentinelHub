
import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class AlertSeverity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AlertStatus(str, enum.Enum):
    NEW = "new"
    IN_REVIEW = "in_review"
    RESOLVED = "resolved"
    FALSE_POSITIVE = "false_positive"


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    rule: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Rule that generated the alert",
    )

    severity: Mapped[AlertSeverity] = mapped_column(
        Enum(
            AlertSeverity,
            name="alert_severity_enum",
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        default=AlertSeverity.LOW,
        server_default=text("'low'"),
        nullable=False,
    )

    status: Mapped[AlertStatus] = mapped_column(
        Enum(
            AlertStatus,
            name="alert_status_enum",
            values_callable=lambda enum_cls: [e.value for e in enum_cls],
        ),
        default=AlertStatus.NEW,
        server_default=text("'new'"),
        nullable=False,
    )

    subject: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Affected user, IP address or entity",
    )

    event_ids: Mapped[list[str]] = mapped_column(
        ARRAY(String(24)),
        default=list,
        server_default=text("'{}'"),
        nullable=False,
        comment="References to MongoDB ObjectIds",
    )

    assigned_to: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    incident_id: Mapped[int | None] = mapped_column(
        ForeignKey("incidents.id", ondelete="SET NULL"),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint(
            "length(rule) >= 5",
            name="check_alert_rule_min_length",
        ),
        CheckConstraint(
            "length(subject) >= 1",
            name="check_alert_subject_min_length",
        ),
        Index("idx_alerts_status_severity", "status", "severity"),
        Index("idx_alerts_created_at", "created_at"),
    )

    def __repr__(self) -> str:
        return (
            f"<Alert(id={self.id}, rule={self.rule!r}, "
            f"severity={self.severity.value!r}, "
            f"status={self.status.value!r})>"
        )
