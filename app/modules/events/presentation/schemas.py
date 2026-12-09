from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import Depends, Query
from pydantic import BaseModel, ConfigDict, Field, IPvAnyAddress

from app.modules.events.domain.enums import EventType
from app.modules.shared.domain.enums import ResponseMessages
from app.modules.shared.presentation.schemas import (
    PaginationMeta,
    PaginationParams,
)

# Built from the enum so the documented values can never drift from the code.
_EVENT_TYPE_VALUES = ", ".join([event_type.value for event_type in EventType])

_TIMESTAMP_EXAMPLE = "2026-07-15T10:30:00Z"
# Example IP from the range reserved for documentation (RFC 5737).
_IP_EXAMPLE = "203.0.113.10"

_EVENT_EXAMPLE: dict[str, Any] = {
    "id": "3f2504e0-4f89-11d3-9a0c-0305e82c3301",
    "type": EventType.LOGIN_FAILED.value,
    "timestamp": _TIMESTAMP_EXAMPLE,
    "user": "johndoe",
    "source_ip": _IP_EXAMPLE,
    "country": "ES",
    "details": {"reason": "wrong_password"},
}


# REQUEST
class CreateRequest(BaseModel):
    type: EventType = Field(
        title="Event Type (Required)",
        description=f"The kind of security event. Allowed values: {_EVENT_TYPE_VALUES}.",
        examples=[EventType.LOGIN_FAILED.value, EventType.FILE_ACCESS.value],
        json_schema_extra={
            "example": EventType.LOGIN_FAILED.value,
            "writeOnly": True,
        },
    )

    user: str = Field(
        title="User (Required)",
        description="The user the event refers to.",
        min_length=1,
        max_length=255,
        examples=["johndoe"],
        json_schema_extra={
            "example": "johndoe",
            "writeOnly": True,
        },
    )

    source_ip: IPvAnyAddress | None = Field(
        default=None,
        title="Source IP (Optional)",
        description="The IPv4 or IPv6 address the event came from.",
        examples=[_IP_EXAMPLE, "2001:db8::1", None],
        json_schema_extra={
            "example": _IP_EXAMPLE,
            "writeOnly": True,
        },
    )

    country: str | None = Field(
        default=None,
        title="Country (Optional)",
        description="The ISO 3166-1 alpha-2 code of the country the event came from.",
        pattern=r"^[A-Za-z]{2}$",
        examples=["ES", "US", None],
        json_schema_extra={
            "example": "ES",
            "writeOnly": True,
        },
    )

    details: dict[str, Any] = Field(
        default_factory=dict,
        title="Details (Optional)",
        description="Free-form extra information about the event.",
        examples=[{"reason": "wrong_password"}, {}],
        json_schema_extra={
            "example": {"reason": "wrong_password"},
            "writeOnly": True,
        },
    )

    model_config = ConfigDict(
        title="CreateRequest",
        str_strip_whitespace=True,
        extra="forbid",
        validate_default=True,
        validate_assignment=True,
        validate_return=True,
        json_schema_extra={
            "description": "Request model for registering a new security event.",
            "example": {
                "type": EventType.LOGIN_FAILED.value,
                "user": "johndoe",
                "source_ip": _IP_EXAMPLE,
                "country": "ES",
                "details": {"reason": "wrong_password"},
            },
            "examples": [
                {
                    "type": EventType.LOGIN_FAILED.value,
                    "user": "johndoe",
                    "source_ip": _IP_EXAMPLE,
                    "country": "ES",
                    "details": {"reason": "wrong_password"},
                },
                {
                    "type": EventType.PASSWORD_RESET.value,
                    "user": "janedoe",
                },
            ],
        },
    )


# PAGINATION
class EventFilterParams:
    def __init__(
        self,
        pagination: Annotated[PaginationParams, Depends()],
        event_type: EventType | None = Query(
            default=None,
            alias="type",
            title="Event Type",
            description=f"Only events of this type. Allowed values: {_EVENT_TYPE_VALUES}.",
            examples=[EventType.LOGIN_FAILED.value],
        ),
        user: str | None = Query(
            default=None,
            min_length=1,
            max_length=255,
            title="User",
            description="Only events of this user.",
            examples=["johndoe"],
        ),
        start_date: datetime | None = Query(
            default=None,
            title="Start Date",
            description="Only events at or after this date and time (ISO 8601, with time zone).",
            examples=["2026-07-01T00:00:00Z"],
        ),
        end_date: datetime | None = Query(
            default=None,
            title="End Date",
            description="Only events at or before this date and time (ISO 8601, with time zone).",
            examples=["2026-07-31T23:59:59Z"],
        ),
    ):
        self.sort_order = pagination.sort_order
        self.page = pagination.page
        self.limit = pagination.limit
        self.offset = pagination.offset
        self.event_type = event_type
        self.user = user
        self.start_date = start_date
        self.end_date = end_date


# RESPONSE
class GetResponse(BaseModel):
    id: UUID = Field(
        title="Event Identifier (Required)",
        description="The unique identifier of the event.",
        examples=["3f2504e0-4f89-11d3-9a0c-0305e82c3301"],
        json_schema_extra={
            "example": "3f2504e0-4f89-11d3-9a0c-0305e82c3301",
            "readOnly": True,
        },
    )

    type: EventType = Field(
        title="Event Type (Required)",
        description="The kind of security event.",
        examples=[EventType.LOGIN_FAILED.value],
        json_schema_extra={
            "example": EventType.LOGIN_FAILED.value,
            "readOnly": True,
        },
    )

    timestamp: datetime = Field(
        title="Timestamp (Required)",
        description="The date and time when the event was registered.",
        examples=[_TIMESTAMP_EXAMPLE],
        json_schema_extra={
            "example": _TIMESTAMP_EXAMPLE,
            "readOnly": True,
        },
    )

    user: str = Field(
        title="User (Required)",
        description="The user the event refers to.",
        examples=["johndoe"],
        json_schema_extra={
            "example": "johndoe",
            "readOnly": True,
        },
    )

    source_ip: IPvAnyAddress | None = Field(
        title="Source IP (Optional)",
        description="The IPv4 or IPv6 address the event came from, or null if unknown.",
        examples=[_IP_EXAMPLE, None],
        json_schema_extra={
            "example": _IP_EXAMPLE,
            "readOnly": True,
        },
    )

    country: str | None = Field(
        title="Country (Optional)",
        description="The ISO 3166-1 alpha-2 code of the country, or null if unknown.",
        examples=["ES", None],
        json_schema_extra={
            "example": "ES",
            "readOnly": True,
        },
    )

    details: dict[str, Any] = Field(
        title="Details (Required)",
        description="Free-form extra information about the event (empty if none).",
        examples=[{"reason": "wrong_password"}, {}],
        json_schema_extra={
            "example": {"reason": "wrong_password"},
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
            "description": "Response model with the stored data of a single security event.",
            "example": _EVENT_EXAMPLE,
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
            "description": "Response model for retrieving the security events that match the filters.",
            "example": {
                "message": ResponseMessages.RETRIEVED.value,
                "events": [_EVENT_EXAMPLE],
                "pagination": {
                    "total": 1,
                    "page": 1,
                    "limit": 20,
                    "total_pages": 1,
                    "has_next": False,
                    "has_prev": False,
                },
            },
        },
    )
