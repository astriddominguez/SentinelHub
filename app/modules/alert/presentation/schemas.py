from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic.json_schema import JsonValue

from app.modules.alert.domain.enums import AlertSeverity, AlertStatus
from app.modules.shared.domain.enums import ResponseMessages
from app.modules.shared.presentation.schemas import PaginationMeta, PaginationParams

# FILTERS
# Built from the enum so the documented values can never drift from the code.
_ALERT_SEVERITY_VALUES = ", ".join([choice.value for choice in AlertSeverity])
_ALERT_STATUS_VALUES = ", ".join([choice.value for choice in AlertStatus])


def _to_utc(value: datetime | None) -> datetime | None:
    # Dates without a time zone are read as UTC, the zone alerts are stored in.
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


class AlertFilterParams:
    def __init__(
        self,
        pagination: Annotated[PaginationParams, Depends()],
        status: AlertStatus | None = Query(
            default=None,
            alias="status",
            title="Alert Status",
            description=(
                f"Return only alerts with this status. Allowed values: {_ALERT_STATUS_VALUES}."
            ),
            examples=[AlertStatus.NEW.value, AlertStatus.IN_REVIEW.value],
        ),
        severity: AlertSeverity | None = Query(
            default=None,
            alias="severity",
            title="Alert Severity",
            description=(
                f"Return only alerts with this severity. Allowed values: {_ALERT_SEVERITY_VALUES}."
            ),
            examples=[AlertSeverity.HIGH.value, AlertSeverity.CRITICAL.value],
        ),
        assigned_to: UUID | None = Query(
            default=None,
            title="Assignee ID",
            description="Return only alerts assigned to this analyst.",
            examples=["3f2504e0-4f89-11d3-9a0c-0305e82c3301"],
        ),
        start_date: datetime | None = Query(
            default=None,
            title="Start Date",
            description=(
                "Return only alerts created at or after this date (ISO 8601). "
                "Dates without a time zone are read as UTC."
            ),
            examples=["2026-12-01T00:00:00Z"],
        ),
        end_date: datetime | None = Query(
            default=None,
            title="End Date",
            description=(
                "Return only alerts created at or before this date (ISO 8601). "
                "Dates without a time zone are read as UTC."
            ),
            examples=["2026-12-31T23:59:59Z"],
        ),
    ):
        self.sort_order = pagination.sort_order
        self.page = pagination.page
        self.limit = pagination.limit
        self.offset = pagination.offset
        self.status = status
        self.severity = severity
        self.assigned_to = assigned_to
        self.start_date = _to_utc(start_date)
        self.end_date = _to_utc(end_date)


# RESPONSES
# Shared by GetResponse and GetAllResponse, so both document the same alerts.
_ALERT_EXAMPLES: list[JsonValue] = [
    {
        "id": "3f2504e0-4f89-11d3-9a0c-0305e82c3301",
        "created_at": "2026-12-10T09:15:42.123000Z",
        "updated_at": "2026-12-10T09:15:42.123000Z",
        "rule": "brute_force",
        "severity": "high",
        "status": "new",
        "subject": "jdoe",
        "event_ids": [
            "a2fad48b-9b81-40a4-b521-88f4d0846f77",
            "938e6bc8-0856-4e17-b5d5-5ba0e66ca83d",
        ],
        "assigned_to": None,
        "incident_id": None,
    },
    {
        "id": "9b2e6f1a-7c4d-4e8b-a5f3-2d1c0b9a8e7f",
        "created_at": "2026-12-10T11:02:07.480000Z",
        "updated_at": "2026-12-10T11:15:07.480000Z",
        "rule": "privilege_escalation",
        "severity": "critical",
        "status": "in_review",
        "subject": "jdoe",
        "event_ids": ["b3fad48b-9b81-40a4-b521-88f4d0846f77"],
        "assigned_to": "4f2504e0-4f89-11d3-9a0c-0305e82c3301",
        "incident_id": None,
    },
    {
        "id": "7c3e6f1a-2d4b-4e8b-a5f3-1d1c0b9a8e7f",
        "created_at": "2026-12-11T08:30:00.000000Z",
        "updated_at": "2026-12-11T10:45:00.000000Z",
        "rule": "unusual_access",
        "severity": "medium",
        "status": "resolved",
        "subject": "svc_backup",
        "event_ids": [
            "c4fad48b-9b81-40a4-b521-88f4d0846f77",
            "d5fad48b-9b81-40a4-b521-88f4d0846f77",
        ],
        "assigned_to": "5f2504e0-4f89-11d3-9a0c-0305e82c3301",
        "incident_id": "6f2504e0-4f89-11d3-9a0c-0305e82c3301",
    },
]


class GetResponse(BaseModel):
    id: UUID = Field(
        title="Alert Identifier",
        description="The unique identifier of the alert.",
        examples=["3f2504e0-4f89-11d3-9a0c-0305e82c3301"],
        json_schema_extra={
            "example": "3f2504e0-4f89-11d3-9a0c-0305e82c3301",
            "readOnly": True,
        },
    )
    created_at: datetime = Field(
        title="Creation Date",
        description="When the alert was created by the server, in UTC.",
        examples=["2026-12-10T09:14:42.123000Z"],
        json_schema_extra={
            "example": "2026-12-10T09:14:42.123000Z",
            "readOnly": True,
        },
    )
    updated_at: datetime = Field(
        title="Update Date",
        description="When the alert was last updated by the server, in UTC.",
        examples=["2026-12-10T09:16:42.123000Z"],
        json_schema_extra={
            "example": "2026-12-10T09:16:42.123000Z",
            "readOnly": True,
        },
    )
    rule: str = Field(
        title="Rule",
        description="Detection rule that generated the alert.",
        examples=["brute_force", "privilege_escalation", "unusual_access"],
        json_schema_extra={
            "example": "brute_force",
            "readOnly": True,
        },
    )
    severity: AlertSeverity = Field(
        title="Alert Severity",
        description=f"Severity of the alert. Allowed values: {_ALERT_SEVERITY_VALUES}.",
        examples=[AlertSeverity.HIGH.value, AlertSeverity.CRITICAL.value],
        json_schema_extra={
            "example": AlertSeverity.HIGH.value,
            "readOnly": True,
        },
    )
    status: AlertStatus = Field(
        title="Alert Status",
        description=f"Current status of the alert. Allowed values: {_ALERT_STATUS_VALUES}.",
        examples=[AlertStatus.NEW.value, AlertStatus.IN_REVIEW.value],
        json_schema_extra={
            "example": AlertStatus.NEW.value,
            "readOnly": True,
        },
    )
    subject: str = Field(
        title="Subject",
        description="Affected user or IP address; the rule decides which.",
        examples=["jdoe", "192.0.2.1", "2001:db8:85a3::8a2e:370:7334"],
        json_schema_extra={
            "example": "jdoe",
            "readOnly": True,
        },
    )
    event_ids: list[UUID] = Field(
        title="Event IDs",
        description="IDs of the events that triggered the alert.",
        examples=[
            ["a2fad48b-9b81-40a4-b521-88f4d0846f77"],
            [
                "a2fad48b-9b81-40a4-b521-88f4d0846f77",
                "938e6bc8-0856-4e17-b5d5-5ba0e66ca83d",
            ],
        ],
        json_schema_extra={
            "example": ["a2fad48b-9b81-40a4-b521-88f4d0846f77"],
            "readOnly": True,
        },
    )
    assigned_to: UUID | None = Field(
        title="Assignee ID",
        description="ID of the analyst the alert is assigned to, if any.",
        examples=["3f2504e0-4f89-11d3-9a0c-0305e82c3301", None],
        json_schema_extra={
            "example": "3f2504e0-4f89-11d3-9a0c-0305e82c3301",
            "readOnly": True,
        },
    )
    incident_id: UUID | None = Field(
        title="Incident ID",
        description="ID of the incident the alert belongs to, if any.",
        examples=["3f2504e0-4f89-11d3-9a0c-0305e82c3301", None],
        json_schema_extra={
            "example": "3f2504e0-4f89-11d3-9a0c-0305e82c3301",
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
            "description": "Response model representing a security alert generated by a detection rule.",
            "example": _ALERT_EXAMPLES[0],
            "examples": _ALERT_EXAMPLES,
        },
    )


class GetAllResponse(BaseModel):
    message: str = ResponseMessages.RETRIEVED.value
    alerts: list[GetResponse]
    pagination: PaginationMeta

    model_config = ConfigDict(
        title="GetAllResponse",
        str_strip_whitespace=True,
        extra="forbid",
        validate_default=True,
        validate_assignment=True,
        validate_return=True,
        json_schema_extra={
            "description": "Response model for retrieving a page of alerts.",
            "example": {
                "message": ResponseMessages.RETRIEVED.value,
                "alerts": _ALERT_EXAMPLES,
                "pagination": {
                    "total": 3,
                    "page": 1,
                    "limit": 20,
                    "total_pages": 1,
                    "has_next": False,
                    "has_prev": False,
                },
            },
        },
    )


# Fixed, so the documentation doesn't change every time the app starts
_EXAMPLE_ANALYST_ID = "3f1e018a-9ed6-494b-90af-d7590b6621e1"


class UpdateRequest(BaseModel):
    status: AlertStatus | None = Field(
        default=None,
        title="Alert Status (Optional)",
        description=(
            "The new status of the alert. Allowed flow: new → in_review → "
            f"resolved | false_positive. Allowed values: {_ALERT_STATUS_VALUES}."
        ),
        examples=[AlertStatus.IN_REVIEW.value, AlertStatus.RESOLVED.value],
        json_schema_extra={
            "example": AlertStatus.IN_REVIEW.value,
            "writeOnly": True,
        },
    )

    assigned_to: UUID | None = Field(
        default=None,
        title="Assigned Analyst (Optional)",
        description=(
            "Identifier of the user who will handle the alert. Only analysts "
            "and admins can be assigned."
        ),
        examples=[_EXAMPLE_ANALYST_ID],
        json_schema_extra={
            "example": _EXAMPLE_ANALYST_ID,
            "writeOnly": True,
        },
    )

    model_config = ConfigDict(
        title="UpdateRequest",
        extra="forbid",
        validate_default=True,
        validate_assignment=True,
        validate_return=True,
        json_schema_extra={
            "description": "Request model for changing the status and/or the "
            "assigned analyst of an alert.",
            "example": {
                "status": AlertStatus.IN_REVIEW.value,
                "assigned_to": _EXAMPLE_ANALYST_ID,
            },
            "examples": [
                {
                    "status": AlertStatus.IN_REVIEW.value,
                    "assigned_to": _EXAMPLE_ANALYST_ID,
                },
                {"status": AlertStatus.RESOLVED.value},
                {"assigned_to": _EXAMPLE_ANALYST_ID},
            ],
        },
    )

    @model_validator(mode="after")
    def validate_at_least_one_field(self) -> "UpdateRequest":
        # An empty body would change nothing: reject it instead of answering 200
        if self.status is None and self.assigned_to is None:
            raise ValueError(
                "At least one field must be provided: status or assigned_to."
            )
        return self
