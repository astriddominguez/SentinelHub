from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Query
from pydantic import BaseModel, ConfigDict, Field, JsonValue

from app.modules.audit.domain.enums import AuditAction, AuditEntity
from app.modules.shared.domain.enums import ResponseMessages
from app.modules.shared.presentation.schemas import PaginationMeta, PaginationParams

# FILTERS
# Built from the enum so the documented values can never drift from the code.
_AUDIT_ACTION_VALUES = ", ".join([choice.value for choice in AuditAction])
_AUDIT_ENTITY_VALUES = ", ".join([choice.value for choice in AuditEntity])


def _to_utc(value: datetime | None) -> datetime | None:
    # Dates without a time zone are read as UTC, the zone audit logs are stored in.
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


class AuditLogFilterParams:
    def __init__(
        self,
        pagination: Annotated[PaginationParams, Depends()],
        user_id: UUID | None = Query(
            default=None,
            title="User ID",
            description="Return only entries made by this user.",
            examples=["3f2504e0-4f89-11d3-9a0c-0305e82c3301"],
        ),
        action: AuditAction | None = Query(
            default=None,
            title="Action",
            description=f"Return only entries with this action. Allowed values: {_AUDIT_ACTION_VALUES}.",
            examples=[AuditAction.ALERT_STATUS_CHANGED.value],
        ),
        entity: AuditEntity | None = Query(
            default=None,
            title="Entity",
            description=f"Return only entries about this type of entity. Allowed values: {_AUDIT_ENTITY_VALUES}.",
            examples=[AuditEntity.ALERT.value],
        ),
        entity_id: str | None = Query(
            default=None,
            title="Entity ID",
            description="Return only entries about the entity with this identifier.",
            examples=["3f2504e0-4f89-11d3-9a0c-0305e82c3301"],
        ),
        start_date: datetime | None = Query(
            default=None,
            title="Start Date",
            description=(
                "Return only entries created at or after this date (ISO 8601). "
                "Dates without a time zone are read as UTC."
            ),
            examples=["2026-12-01T00:00:00Z"],
        ),
        end_date: datetime | None = Query(
            default=None,
            title="End Date",
            description=(
                "Return only entries created at or before this date (ISO 8601). "
                "Dates without a time zone are read as UTC."
            ),
            examples=["2026-12-31T23:59:59Z"],
        ),
    ):
        self.sort_order = pagination.sort_order
        self.page = pagination.page
        self.limit = pagination.limit
        self.offset = pagination.offset
        self.user_id = user_id
        self.action = action
        self.entity = entity
        self.entity_id = entity_id
        self.start_date = _to_utc(start_date)
        self.end_date = _to_utc(end_date)


# RESPONSES
# Shared by GetResponse and GetAllResponse, so both document the same entries.
_AUDIT_LOG_EXAMPLES: list[JsonValue] = [
    {
        "id": "8a1b2c3d-4e5f-4a6b-9c7d-0e1f2a3b4c5d",
        "created_at": "2026-12-10T11:15:07.480000Z",
        "user_id": "4f2504e0-4f89-11d3-9a0c-0305e82c3301",
        "action": "alert.status_changed",
        "entity": "alert",
        "entity_id": "9b2e6f1a-7c4d-4e8b-a5f3-2d1c0b9a8e7f",
        "old_value": {"status": "new"},
        "new_value": {"status": "in_review"},
    },
    {
        "id": "1f2e3d4c-5b6a-4978-8a9b-0c1d2e3f4a5b",
        "created_at": "2026-12-10T11:14:02.100000Z",
        "user_id": "4f2504e0-4f89-11d3-9a0c-0305e82c3301",
        "action": "alert.assigned",
        "entity": "alert",
        "entity_id": "9b2e6f1a-7c4d-4e8b-a5f3-2d1c0b9a8e7f",
        "old_value": {"assigned_to": None},
        "new_value": {"assigned_to": "4f2504e0-4f89-11d3-9a0c-0305e82c3301"},
    },
]


class GetResponse(BaseModel):
    id: UUID = Field(description="Identifier of the entry.")
    created_at: datetime = Field(description="When the action was done (UTC).")
    user_id: UUID | None = Field(
        description="User who did the action. Null if the user was deleted or it was the system."
    )
    action: AuditAction = Field(description="What was done.")
    entity: AuditEntity = Field(description="Type of the entity that was changed.")
    entity_id: str = Field(description="Identifier of the entity that was changed.")
    old_value: JsonValue | None = Field(description="Value before the change.")
    new_value: JsonValue | None = Field(description="Value after the change.")

    model_config = ConfigDict(
        title="GetResponse",
        extra="forbid",
        json_schema_extra={
            "description": "Response model representing one entry of the audit log.",
            "example": _AUDIT_LOG_EXAMPLES[0],
            "examples": _AUDIT_LOG_EXAMPLES,
        },
    )


class GetAllResponse(BaseModel):
    message: str = ResponseMessages.RETRIEVED.value
    audit_logs: list[GetResponse]
    pagination: PaginationMeta

    model_config = ConfigDict(
        title="GetAllResponse",
        extra="forbid",
        json_schema_extra={
            "description": "Response model for retrieving a page of audit log entries.",
            "example": {
                "message": ResponseMessages.RETRIEVED.value,
                "audit_logs": _AUDIT_LOG_EXAMPLES,
                "pagination": {
                    "total": 2,
                    "page": 1,
                    "limit": 20,
                    "total_pages": 1,
                    "has_next": False,
                    "has_prev": False,
                },
            },
        },
    )
