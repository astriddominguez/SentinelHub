from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Query
from pydantic import BaseModel, ConfigDict, Field, JsonValue

from app.modules.incident.domain.entities import (
    DESCRIPTION_MAX_LENGTH,
    TITLE_MAX_LENGTH,
    TITLE_MIN_LENGTH,
)
from app.modules.incident.domain.enums import IncidentStatus
from app.modules.shared.domain.enums import ResponseMessages
from app.modules.shared.presentation.schemas import PaginationMeta, PaginationParams

# Most alerts one request can group: keeps a single request small
ALERT_IDS_MAX_LENGTH = 100

_INCIDENT_STATUS_VALUES = ", ".join([choice.value for choice in IncidentStatus])


# FILTERS
class IncidentFilterParams:
    def __init__(
        self,
        pagination: Annotated[PaginationParams, Depends()],
        status: IncidentStatus | None = Query(
            default=None,
            title="Incident Status",
            description=f"Return only incidents with this status. Allowed values: {_INCIDENT_STATUS_VALUES}.",
            examples=[IncidentStatus.OPEN.value],
        ),
    ):
        self.sort_order = pagination.sort_order
        self.page = pagination.page
        self.limit = pagination.limit
        self.offset = pagination.offset
        self.status = status


# REQUESTS
class CreateRequest(BaseModel):
    title: str = Field(
        min_length=TITLE_MIN_LENGTH,
        max_length=TITLE_MAX_LENGTH,
        description="Short title of the incident.",
    )
    description: str | None = Field(
        default=None,
        max_length=DESCRIPTION_MAX_LENGTH,
        description="Detailed description of the incident.",
    )
    alert_ids: list[UUID] = Field(
        default_factory=list,
        max_length=ALERT_IDS_MAX_LENGTH,
        description="Alerts to group into the incident. None of them can belong to another incident.",
    )

    model_config = ConfigDict(
        title="CreateRequest",
        str_strip_whitespace=True,
        extra="forbid",
        json_schema_extra={
            "example": {
                "title": "Brute force against jdoe",
                "description": "Several failed logins followed by a success from a new IP.",
                "alert_ids": ["87c0e16d-8068-4495-86d8-96f2412dfb6a"],
            }
        },
    )


# RESPONSES
_INCIDENT_EXAMPLES: list[JsonValue] = [
    {
        "id": "5d1c2b3a-4e5f-4a6b-9c7d-0e1f2a3b4c5d",
        "created_at": "2026-12-22T10:00:00.000000Z",
        "updated_at": "2026-12-22T10:00:00.000000Z",
        "title": "Brute force against jdoe",
        "description": "Several failed logins followed by a success from a new IP.",
        "status": "open",
        "created_by": "3f1e018a-9ed6-494b-90af-d7590b6621e1",
    },
]


class GetResponse(BaseModel):
    id: UUID = Field(description="Identifier of the incident.")
    created_at: datetime = Field(description="When the incident was created (UTC).")
    updated_at: datetime = Field(
        description="When the incident was last changed (UTC)."
    )
    title: str = Field(description="Short title of the incident.")
    description: str | None = Field(description="Detailed description of the incident.")
    status: IncidentStatus = Field(description="Status of the incident.")
    created_by: UUID = Field(description="User who created the incident.")

    model_config = ConfigDict(
        title="GetResponse",
        extra="forbid",
        json_schema_extra={
            "description": "Response model representing an incident.",
            "example": _INCIDENT_EXAMPLES[0],
            "examples": _INCIDENT_EXAMPLES,
        },
    )


class GetAllResponse(BaseModel):
    message: str = ResponseMessages.RETRIEVED.value
    incidents: list[GetResponse]
    pagination: PaginationMeta

    model_config = ConfigDict(
        title="GetAllResponse",
        extra="forbid",
        json_schema_extra={
            "description": "Response model for retrieving a page of incidents.",
            "example": {
                "message": ResponseMessages.RETRIEVED.value,
                "incidents": _INCIDENT_EXAMPLES,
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
