import uuid
from datetime import datetime, timezone
from sqlalchemy import DateTime, String, Integer, Boolean, CheckConstraint, Index, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.incidents import Incident
    from app.models.audit_log import AuditLog

from app.models.base import Base


# 2. Modelo User
class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), 
        primary_key=True, 
        default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, server_default=text("true"))
    failed_login_attempts: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        server_default=text("0"),
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=text("CURRENT_TIMESTAMP"),
        nullable=False,
    )

    created_incidents: Mapped[list["Incident"]] = relationship(
        back_populates="creator",
    )

    audit_logs: Mapped[list["AuditLog"]] = relationship(
        back_populates="user",
    )

    __table_args__ = (
        CheckConstraint("length(email) >= 5", name="check_email_min_length"),
        CheckConstraint("failed_login_attempts >= 0", name="check_positive_attempts"),
        Index("idx_usuario_email_active", "email", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<Usuario(id={self.id}, email={self.email}, is_active={self.is_active})>"

