import json
from datetime import UTC, datetime, timedelta, timezone
from typing import Annotated, Any

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, ValidationError

from app.modules.events.domain.entities import Event
from app.modules.events.domain.enums import EventType
from app.modules.events.presentation.schemas import (
    DETAILS_MAX_BYTES,
    DETAILS_MAX_DEPTH,
    DETAILS_MAX_KEYS,
    CreateEventResponse,
    CreateRequest,
    EventFilterParams,
    GetAllResponse,
    GetResponse,
    _to_utc,
)
from app.modules.shared.domain.enums import ResponseMessages
from app.modules.shared.presentation.schemas import PaginationMeta

# Sent as JSON would send it: plain strings, not enums or IP objects.
VALID_EVENT: dict[str, Any] = {
    "type": EventType.PERMISSION_CHANGED.value,
    "user": "astriddominguez",
    "source_ip": "203.0.113.42",
    "country": "ES",
    "details": {"permission": "admin", "previous": "viewer", "changed_by": "root"},
}


def assert_fails_on(field: str, data: dict) -> None:
    """The request is rejected, and because of `field`, not of anything else."""
    with pytest.raises(ValidationError) as exc:
        CreateRequest(**data)

    assert [error["loc"][0] for error in exc.value.errors()] == [field]


def nested(levels: int) -> dict[str, Any]:
    """A dict nested `levels` levels deep: nested(2) == {"level": {"level": "value"}}."""
    result: dict[str, Any] = {"level": "value"}
    for _ in range(levels - 1):
        result = {"level": result}
    return result


def details_of_size(size: int) -> dict:
    """A one-key dict whose JSON is exactly `size` characters long."""
    base_size = len(json.dumps({"value": ""}))
    return {"value": "x" * (size - base_size)}


# CREATE REQUEST
def test_create_request_valid():
    request = CreateRequest(**VALID_EVENT)

    assert request.user == VALID_EVENT["user"]
    assert request.type is EventType.PERMISSION_CHANGED
    assert str(request.source_ip) == VALID_EVENT["source_ip"]
    assert request.country == VALID_EVENT["country"]
    assert request.details == VALID_EVENT["details"]


def test_create_request_builds_a_valid_event():
    request = CreateRequest(**VALID_EVENT)

    event = Event(**request.model_dump())

    assert event.user == VALID_EVENT["user"]
    assert str(event.source_ip) == VALID_EVENT["source_ip"]


@pytest.mark.parametrize("key", ["user", "type"])
def test_required_values_missing(key):
    data = {**VALID_EVENT}
    data.pop(key)

    assert_fails_on(key, data)


@pytest.mark.parametrize(
    ("key", "expected"),
    [
        ("source_ip", None),
        ("country", None),
        ("details", {}),
    ],
)
def test_optional_values_missing(key, expected):
    data = {**VALID_EVENT}
    data.pop(key)

    request = CreateRequest(**data)

    assert getattr(request, key) == expected


@pytest.mark.parametrize("key", ["source_ip", "country"])
def test_optional_values_explicit_null(key):
    request = CreateRequest(**{**VALID_EVENT, key: None})

    assert getattr(request, key) is None


def test_unknown_field_rejected():
    assert_fails_on("timestamp", {**VALID_EVENT, "timestamp": "2026-12-10T09:00:00Z"})


def test_invalid_type():
    assert_fails_on("type", {**VALID_EVENT, "type": "login_maybe"})


def test_user_is_stripped():
    request = CreateRequest(**{**VALID_EVENT, "user": "  jdoe  "})

    assert request.user == "jdoe"


@pytest.mark.parametrize(
    "user",
    [
        "",
        "   ",
        "ab",
        "a" * 101,
        "astrid@",
        "@astrid",
        "astrid dominguez",
    ],
)
def test_invalid_user(user):
    assert_fails_on("user", {**VALID_EVENT, "user": user})


@pytest.mark.parametrize("source_ip", ["192.168.1.1", "2001:db8::8a2e:370:7334"])
def test_valid_source_ip(source_ip):
    request = CreateRequest(**{**VALID_EVENT, "source_ip": source_ip})

    assert str(request.source_ip) == source_ip


@pytest.mark.parametrize(
    "source_ip",
    [
        "",
        "400.111.000",
        "234.1291.121.121.121.121",
        "holahol",
    ],
)
def test_invalid_source_ip(source_ip):
    assert_fails_on("source_ip", {**VALID_EVENT, "source_ip": source_ip})


def test_lowercase_country_accepted():
    # The schema only checks the shape; the domain turns it into "ES".
    request = CreateRequest(**{**VALID_EVENT, "country": "es"})

    assert Event(**request.model_dump()).country == "ES"


@pytest.mark.parametrize("country", ["esa", "e", "1a", ""])
def test_invalid_country(country):
    assert_fails_on("country", {**VALID_EVENT, "country": country})


def test_details_empty():
    request = CreateRequest(**{**VALID_EVENT, "details": {}})

    assert request.details == {}


def test_details_max_keys():
    details = {f"key_{i}": i for i in range(DETAILS_MAX_KEYS)}

    request = CreateRequest(**{**VALID_EVENT, "details": details})

    assert len(request.details) == DETAILS_MAX_KEYS


def test_details_exceed_max_keys():
    details = {f"key_{i}": i for i in range(DETAILS_MAX_KEYS + 1)}

    assert_fails_on("details", {**VALID_EVENT, "details": details})


def test_details_max_depth():
    details = nested(DETAILS_MAX_DEPTH)

    request = CreateRequest(**{**VALID_EVENT, "details": details})

    assert request.details == details


def test_details_exceed_max_depth():
    assert_fails_on(
        "details", {**VALID_EVENT, "details": nested(DETAILS_MAX_DEPTH + 1)}
    )


def test_details_lists_count_as_depth():
    # {"level": [ {"level": [ ... ]} ]}: every list is one more level.
    value: dict | str = "value"
    for _ in range(DETAILS_MAX_DEPTH):
        value = {"level": [value]}

    assert_fails_on("details", {**VALID_EVENT, "details": value})


def test_details_max_bytes():
    details = details_of_size(DETAILS_MAX_BYTES)

    request = CreateRequest(**{**VALID_EVENT, "details": details})

    assert len(json.dumps(request.details)) == DETAILS_MAX_BYTES


def test_details_exceed_max_bytes():
    details = details_of_size(DETAILS_MAX_BYTES + 1)

    assert_fails_on("details", {**VALID_EVENT, "details": details})


# FILTER PARAMS
@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, None),
        # Without a time zone: read as UTC.
        (datetime(2026, 12, 1, 10, 0), datetime(2026, 12, 1, 10, 0, tzinfo=UTC)),
        # With another time zone: converted to UTC.
        (
            datetime(2026, 12, 1, 10, 0, tzinfo=timezone(timedelta(hours=2))),
            datetime(2026, 12, 1, 8, 0, tzinfo=UTC),
        ),
    ],
)
def test_to_utc(value, expected):
    result = _to_utc(value)

    assert result == expected
    if result is not None:
        assert result.tzinfo == UTC


@pytest.fixture
def filters_client() -> TestClient:
    """A throwaway app that echoes what EventFilterParams parsed from the URL."""
    app = FastAPI()

    @app.get("/events")
    def list_events(params: Annotated[EventFilterParams, Depends()]) -> dict:
        return {
            "event_type": params.event_type,
            "user": params.user,
            "start_date": params.start_date,
            "end_date": params.end_date,
            "page": params.page,
            "limit": params.limit,
            "offset": params.offset,
            "sort_order": params.sort_order,
        }

    return TestClient(app)


def test_filters_all_optional(filters_client):
    response = filters_client.get("/events")

    assert response.status_code == 200
    body = response.json()
    assert body["event_type"] is None
    assert body["user"] is None
    assert body["start_date"] is None
    assert body["end_date"] is None
    assert body["page"] == 1
    assert body["offset"] == 0


def test_filters_parsed(filters_client):
    response = filters_client.get(
        "/events",
        params={
            "type": "login_failed",
            "user": "jdoe",
            "start_date": "2026-12-01T00:00:00",
            "end_date": "2026-12-31T23:59:59+02:00",
            "page": 3,
            "limit": 10,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["event_type"] == EventType.LOGIN_FAILED.value
    assert body["user"] == "jdoe"
    assert body["start_date"] == "2026-12-01T00:00:00Z"
    assert body["end_date"] == "2026-12-31T21:59:59Z"
    assert body["offset"] == 20


def test_filters_type_uses_alias(filters_client):
    # The query param is "type"; "event_type" is only the Python name.
    response = filters_client.get("/events", params={"event_type": "login_failed"})

    assert response.status_code == 200
    assert response.json()["event_type"] is None


@pytest.mark.parametrize(
    ("param", "value"),
    [
        ("type", "login_maybe"),
        ("user", "a b"),
        ("user", "ab"),
        ("start_date", "yesterday"),
        ("page", "0"),
        ("limit", "101"),
    ],
)
def test_invalid_filters(filters_client, param, value):
    response = filters_client.get("/events", params={param: value})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", param]


# RESPONSES
@pytest.fixture
def event() -> Event:
    return Event(
        type=EventType.FILE_ACCESS,
        user="svc_backup",
        source_ip="10.0.0.1",
        details={"path": "/srv/finance/payroll.xlsx", "action": "read"},
    )


def test_create_event_response(event):
    response = CreateEventResponse(id=event.id, timestamp=event.timestamp)

    assert response.model_dump() == {"id": event.id, "timestamp": event.timestamp}


def test_get_response_from_event(event):
    response = GetResponse(
        id=event.id,
        type=event.type,
        timestamp=event.timestamp,
        user=event.user,
        source_ip=event.source_ip,
        country=event.country,
        details=event.details,
    )

    body = json.loads(response.model_dump_json())
    assert body["id"] == str(event.id)
    assert body["type"] == EventType.FILE_ACCESS.value
    assert body["source_ip"] == "10.0.0.1"
    assert body["country"] is None


def test_get_response_does_not_revalidate_stored_data(event):
    # Stored before a stricter rule: the response must still be built, not a 500.
    response = GetResponse(
        id=event.id,
        type=event.type,
        timestamp=event.timestamp,
        user="old.user-name",
        source_ip=None,
        country=None,
        details={f"key_{i}": i for i in range(DETAILS_MAX_KEYS + 3)},
    )

    assert response.user == "old.user-name"
    assert len(response.details) == DETAILS_MAX_KEYS + 3


@pytest.mark.parametrize("key", ["source_ip", "country", "details"])
def test_get_response_fields_always_required(event, key):
    data = {
        "id": event.id,
        "type": event.type,
        "timestamp": event.timestamp,
        "user": event.user,
        "source_ip": event.source_ip,
        "country": event.country,
        "details": event.details,
    }
    data.pop(key)

    with pytest.raises(ValidationError):
        GetResponse(**data)


def test_get_all_response_default_message():
    response = GetAllResponse(
        events=[],
        pagination=PaginationMeta(
            total=0,
            page=1,
            limit=20,
            total_pages=0,
            has_next=False,
            has_prev=False,
        ),
    )

    assert response.message == ResponseMessages.RETRIEVED.value
    assert response.events == []


# DOCUMENTATION
@pytest.mark.parametrize(
    "model", [CreateRequest, CreateEventResponse, GetResponse, GetAllResponse]
)
def test_documented_examples_are_valid(model: type[BaseModel]):
    schema = model.model_json_schema()
    examples = [schema["example"], *schema.get("examples", [])]

    for example in examples:
        model(**example)
