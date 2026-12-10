import json
from datetime import UTC, datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import Depends, Query
from pydantic import BaseModel, ConfigDict, Field, IPvAnyAddress, field_validator

from app.modules.events.domain.enums import EventType
from app.modules.shared.domain.enums import ResponseMessages
from app.modules.shared.presentation.schemas import (
    CreateResponse as CreateResponse,  # noqa: PLC0414
)
from app.modules.shared.presentation.schemas import (
    PaginationMeta,
    PaginationParams,
)

DETAILS_MAX_KEYS = 5
DETAILS_MAX_DEPTH = 3
DETAILS_MAX_BYTES = 4096


def _depth(value: Any) -> int:
    if isinstance(value, dict):
        return 1 + max((_depth(item) for item in value.values()), default=0)
    if isinstance(value, list):
        return 1 + max((_depth(item) for item in value), default=0)
    return 0


# REQUEST
class CreateRequest(BaseModel):
    type: EventType = Field(
        title="Type (required)",
        description=(
            "The type of event. Must be one of the following: "
            f"{', '.join([choice.value for choice in EventType])}."
        ),
        examples=[
            EventType.LOGIN_FAILED.value,
            EventType.PERMISSION_CHANGED.value,
            EventType.FILE_ACCESS.value,
        ],
        json_schema_extra={
            "example": EventType.LOGIN_FAILED.value,
            "writeOnly": True,
        },
    )

    user: str = Field(
        title="User (required)",
        description="Username for whom the event has been detected.",
        min_length=3,
        max_length=100,
        pattern=r"^[a-zA-Z0-9_]+$",
        examples=["jdoe", "admin", "svc_backup"],
        json_schema_extra={
            "example": "jdoe",
            "writeOnly": True,
        },
    )

    source_ip: IPvAnyAddress | None = Field(
        default=None,
        title="Source IP (optional)",
        description="IPv4 or IPv6 address from which the event was reported.",
        examples=["203.0.113.42", "2001:db8::8a2e:370:7334", None],
        json_schema_extra={
            "example": "203.0.113.42",
            "writeOnly": True,
        },
    )

    country: str | None = Field(
        default=None,
        title="Country (optional)",
        description="ISO 3166-1 alpha-2 code of the country from which the event was reported.",
        pattern=r"^[A-Za-z]{2}$",
        examples=["ES", "US", None],
        json_schema_extra={
            "example": "ES",
            "writeOnly": True,
        },
    )

    details: dict[str, Any] = Field(
        default_factory=dict,
        max_length=DETAILS_MAX_KEYS,
        title="Details (optional)",
        description="Additional information about the event.",
        examples=[
            {"reason": "invalid_password", "attempt": 3},
            {"permission": "admin", "previous": "viewer", "changed_by": "root"},
            {"path": "/srv/finance/payroll.xlsx", "action": "read"},
            {},
        ],
        json_schema_extra={
            "example": {"reason": "invalid_password", "attempt": 3},
            "writeOnly": True,
        },
    )

    @field_validator("details")
    @classmethod
    def validate_details(cls, request: dict[str, Any]) -> dict[str, Any]:
        if _depth(request) > DETAILS_MAX_DEPTH:
            raise ValueError(
                f"Details can't be nested more than {DETAILS_MAX_DEPTH} levels deep."
            )
        if len(json.dumps(request, default=str)) > DETAILS_MAX_BYTES:
            raise ValueError(f"Details can't be larger than {DETAILS_MAX_BYTES} bytes.")
        return request

    model_config = ConfigDict(
        title="CreateRequest",
        str_strip_whitespace=True,
        extra="forbid",
        validate_default=True,
        validate_assignment=True,
        validate_return=True,
        json_schema_extra={
            "description": "Request model for creating a new event.",
            "example": {
                "type": EventType.LOGIN_FAILED.value,
                "user": "jdoe",
                "source_ip": "203.0.113.42",
                "country": "ES",
                "details": {"reason": "invalid_password", "attempt": 3},
            },
            "examples": [
                {
                    "type": EventType.LOGIN_FAILED.value,
                    "user": "jdoe",
                    "source_ip": "203.0.113.42",
                    "country": "ES",
                    "details": {"reason": "invalid_password", "attempt": 3},
                },
                {
                    "type": EventType.PERMISSION_CHANGED.value,
                    "user": "admin",
                    "source_ip": "2001:db8::8a2e:370:7334",
                    "country": "US",
                    "details": {
                        "permission": "admin",
                        "previous": "viewer",
                        "changed_by": "root",
                    },
                },
                {
                    "type": EventType.FILE_ACCESS.value,
                    "user": "svc_backup",
                    "details": {"path": "/srv/finance/payroll.xlsx", "action": "read"},
                },
            ],
        },
    )


# RESPONSE
class CreateEventResponse(BaseModel):
    id: UUID = Field(
        title="Event Identifier (required)",
        description="The unique identifier assigned to the event.",
        examples=["3f2504e0-4f89-11d3-9a0c-0305e82c3301"],
        json_schema_extra={
            "example": "3f2504e0-4f89-11d3-9a0c-0305e82c3301",
            "readOnly": True,
        },
    )

    timestamp: datetime = Field(
        title="Timestamp (required)",
        description="When the event was registered by the server, in UTC.",
        examples=["2026-12-10T09:15:42.123000Z"],
        json_schema_extra={
            "example": "2026-12-10T09:15:42.123000Z",
            "readOnly": True,
        },
    )

    model_config = ConfigDict(
        title="CreateEventResponse",
        str_strip_whitespace=True,
        extra="forbid",
        validate_default=True,
        validate_assignment=True,
        validate_return=True,
        json_schema_extra={
            "description": "Response model for a successful event creation. Returns the identifier and the timestamp assigned by the server.",
            "example": {
                "id": "3f2504e0-4f89-11d3-9a0c-0305e82c3301",
                "timestamp": "2026-12-10T09:15:42.123000Z",
            },
            "examples": [
                {
                    "id": "3f2504e0-4f89-11d3-9a0c-0305e82c3301",
                    "timestamp": "2026-12-10T09:15:42.123000Z",
                },
                {
                    "id": "9b2e6f1a-7c4d-4e8b-a5f3-2d1c0b9a8e7f",
                    "timestamp": "2026-12-10T11:02:07.480000Z",
                },
            ],
        },
    )


# FILTERS
# Built from the enum so the documented values can never drift from the code.
_EVENT_TYPE_VALUES = ", ".join([choice.value for choice in EventType])


def _to_utc(value: datetime | None) -> datetime | None:
    # Dates without a time zone are read as UTC, the zone events are stored in.
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


class EventFilterParams:
    def __init__(
        self,
        pagination: Annotated[PaginationParams, Depends()],
        event_type: EventType | None = Query(
            default=None,
            alias="type",
            title="Event Type",
            description=(
                f"Return only events of this type. Allowed values: {_EVENT_TYPE_VALUES}."
            ),
            examples=[EventType.LOGIN_FAILED.value, EventType.FILE_ACCESS.value],
        ),
        user: str | None = Query(
            default=None,
            min_length=3,
            max_length=100,
            pattern=r"^[a-zA-Z0-9_]+$",
            title="User",
            description="Return only events of this username.",
            examples=["jdoe", "svc_backup"],
        ),
        start_date: datetime | None = Query(
            default=None,
            title="Start Date",
            description=(
                "Return only events registered at or after this date (ISO 8601). "
                "Dates without a time zone are read as UTC."
            ),
            examples=["2026-12-01T00:00:00Z"],
        ),
        end_date: datetime | None = Query(
            default=None,
            title="End Date",
            description=(
                "Return only events registered at or before this date (ISO 8601). "
                "Dates without a time zone are read as UTC."
            ),
            examples=["2026-12-31T23:59:59Z"],
        ),
    ):
        self.sort_order = pagination.sort_order
        self.page = pagination.page
        self.limit = pagination.limit
        self.offset = pagination.offset
        self.event_type = event_type
        self.user = user
        self.start_date = _to_utc(start_date)
        self.end_date = _to_utc(end_date)


class GetResponse(BaseModel):
    id: UUID = Field(
        title="Event Identifier",
        description="The unique identifier of the event.",
        examples=["3f2504e0-4f89-11d3-9a0c-0305e82c3301"],
        json_schema_extra={
            "example": "3f2504e0-4f89-11d3-9a0c-0305e82c3301",
            "readOnly": True,
        },
    )

    type: EventType = Field(
        title="Type",
        description=f"The type of event. One of: {_EVENT_TYPE_VALUES}.",
        examples=[
            EventType.LOGIN_FAILED.value,
            EventType.PERMISSION_CHANGED.value,
            EventType.FILE_ACCESS.value,
        ],
        json_schema_extra={
            "example": EventType.LOGIN_FAILED.value,
            "readOnly": True,
        },
    )

    timestamp: datetime = Field(
        title="Timestamp",
        description="When the event was registered by the server, in UTC.",
        examples=["2026-12-10T09:15:42.123000Z"],
        json_schema_extra={
            "example": "2026-12-10T09:15:42.123000Z",
            "readOnly": True,
        },
    )

    user: str = Field(
        title="User",
        description="Username for whom the event has been detected.",
        examples=["jdoe", "admin", "svc_backup"],
        json_schema_extra={
            "example": "jdoe",
            "readOnly": True,
        },
    )

    source_ip: IPvAnyAddress | None = Field(
        title="Source IP (nullable)",
        description="IPv4 or IPv6 address from which the event was reported, or null if unknown.",
        examples=["203.0.113.42", "2001:db8::8a2e:370:7334", None],
        json_schema_extra={
            "example": "203.0.113.42",
            "readOnly": True,
        },
    )

    country: str | None = Field(
        title="Country (nullable)",
        description="ISO 3166-1 alpha-2 code of the country from which the event was reported, or null if unknown.",
        examples=["ES", "US", None],
        json_schema_extra={
            "example": "ES",
            "readOnly": True,
        },
    )

    details: dict[str, Any] = Field(
        title="Details",
        description="Additional information about the event. Empty if none was reported.",
        examples=[
            {"reason": "invalid_password", "attempt": 3},
            {"permission": "admin", "previous": "viewer", "changed_by": "root"},
            {"path": "/srv/finance/payroll.xlsx", "action": "read"},
            {},
        ],
        json_schema_extra={
            "example": {"reason": "invalid_password", "attempt": 3},
            "readOnly": True,
        },
    )

    model_config = ConfigDict(
        title="GetResponse",
        str_strip_whitespace=True,
        extra="forbid",
        validate_default=True,
        validate_assignment=True,
        validate_return=True,
        json_schema_extra={
            "description": "Response model for a single security event.",
            "example": {
                "id": "3f2504e0-4f89-11d3-9a0c-0305e82c3301",
                "type": EventType.LOGIN_FAILED.value,
                "timestamp": "2026-12-10T09:15:42.123000Z",
                "user": "jdoe",
                "source_ip": "203.0.113.42",
                "country": "ES",
                "details": {"reason": "invalid_password", "attempt": 3},
            },
            "examples": [
                {
                    "id": "3f2504e0-4f89-11d3-9a0c-0305e82c3301",
                    "type": EventType.LOGIN_FAILED.value,
                    "timestamp": "2026-12-10T09:15:42.123000Z",
                    "user": "jdoe",
                    "source_ip": "203.0.113.42",
                    "country": "ES",
                    "details": {"reason": "invalid_password", "attempt": 3},
                },
                {
                    "id": "9b2e6f1a-7c4d-4e8b-a5f3-2d1c0b9a8e7f",
                    "type": EventType.FILE_ACCESS.value,
                    "timestamp": "2026-12-10T11:02:07.480000Z",
                    "user": "svc_backup",
                    "source_ip": None,
                    "country": None,
                    "details": {"path": "/srv/finance/payroll.xlsx", "action": "read"},
                },
            ],
        },
    )


class GetAllResponse(BaseModel):
    message: str = ResponseMessages.RETRIEVED.value
    events: list[GetResponse]
    pagination: PaginationMeta

    model_config = ConfigDict(
        title="GetAllResponse",
        str_strip_whitespace=True,
        extra="forbid",
        validate_default=True,
        validate_assignment=True,
        validate_return=True,
        json_schema_extra={
            "description": "Response model for retrieving a page of events.",
            "example": {
                "message": ResponseMessages.RETRIEVED.value,
                "events": [
                    {
                        "id": "3f2504e0-4f89-11d3-9a0c-0305e82c3301",
                        "type": EventType.LOGIN_FAILED.value,
                        "timestamp": "2026-12-10T09:15:42.123000Z",
                        "user": "jdoe",
                        "source_ip": "203.0.113.42",
                        "country": "ES",
                        "details": {"reason": "invalid_password", "attempt": 3},
                    },
                    {
                        "id": "9b2e6f1a-7c4d-4e8b-a5f3-2d1c0b9a8e7f",
                        "type": EventType.FILE_ACCESS.value,
                        "timestamp": "2026-12-10T11:02:07.480000Z",
                        "user": "svc_backup",
                        "source_ip": None,
                        "country": None,
                        "details": {
                            "path": "/srv/finance/payroll.xlsx",
                            "action": "read",
                        },
                    },
                ],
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
