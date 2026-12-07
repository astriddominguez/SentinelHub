from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import UUID as SQUID
from sqlalchemy import Boolean, DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.modules.shared.application.utils import APP_TIMEZONE


class Base(DeclarativeBase):
    __mapper_args__: Any = {"eager_defaults": True}  # noqa: RUF012


class BaseModel(Base):
    __abstract__ = True

    id: Mapped[UUID] = mapped_column(
        SQUID(as_uuid=True),
        name="id",
        comment="Unique identifier of the record",
        primary_key=True,
        server_default=func.gen_random_uuid(),
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        name="is_active",
        comment="Indicates whether the record is active",
        default=True,
        server_default="true",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        name="created_at",
        comment="Timestamp when the record was created",
        default=lambda: datetime.now(APP_TIMEZONE),
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        name="updated_at",
        comment="Timestamp when the record was last updated",
        default=lambda: datetime.now(APP_TIMEZONE),
        server_default=func.now(),
        onupdate=func.now(),
    )
