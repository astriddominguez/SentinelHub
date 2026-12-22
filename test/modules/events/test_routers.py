from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from http import HTTPStatus
from ipaddress import IPv4Address
from typing import Any
from unittest.mock import AsyncMock
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from httpx import Response

from app.app import app
from app.core.security import (
    _resolve_access_token_authentication,
    get_authentication_cache,
    get_authentication_repository,
)
from app.modules.authentication.domain.entities import (
    AccessToken,
    Authentication,
    RefreshToken,
)
from app.modules.events.application.exceptions import (
    EventIdNotFoundException,
    EventInvalidDateRangeException,
)
from app.modules.events.domain.entities import Event, EventList
from app.modules.events.domain.enums import EventType
from app.modules.events.presentation.dependencies import get_event_use_cases
from app.modules.shared.domain.entities import Pagination
from app.modules.shared.domain.enums import Role, SortOrder
from app.modules.user.domain.entities import User

URL = "/api/v1/event/"
EVENT_ID = UUID("4e4ede68-8444-4e82-8ed8-73889f43253b")
TIMESTAMP = datetime(2026, 12, 9, 10, 30, 15, 123000, tzinfo=UTC)

VALID_PAYLOAD = {
    "type": "login_failed",
    "user": "jdoe",
    "source_ip": "192.168.1.10",
    "country": "ES",
    "details": {"reason": "wrong_password"},
}


# -------------------------
# Helpers and fixtures
# -------------------------


def make_authentication(role: Role) -> Callable[[], Authentication]:
    # Replaces the token resolver, so authenticate_analyst still runs for real
    # and checks both the role and the path rules in settings.
    def resolver() -> Authentication:
        return Authentication(
            user=User(email=f"{role.value}@example.com", role=role),
            refresh_token=RefreshToken(access_token=AccessToken(permission=role)),
        )

    return resolver


def data(response: Response) -> dict[str, Any]:
    # ResponseFormattingMiddleware wraps every body in {code, ..., details}.
    body: dict[str, Any] = response.json()["details"]["data"]
    return body


@pytest.fixture
def event() -> Event:
    return Event(
        id=EVENT_ID,
        type=EventType.LOGIN_FAILED,
        timestamp=TIMESTAMP,
        user="jdoe",
        source_ip=IPv4Address("192.168.1.10"),
        country="ES",
        details={"reason": "wrong_password"},
    )


@pytest.fixture
def use_cases() -> AsyncMock:
    return AsyncMock()


@pytest.fixture(autouse=True)
def evaluate_event(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    # TestClient runs background tasks for real: replace the detection so the
    # router tests never touch Postgres or Redis. It is patched in the router
    # module, because the router imported the function by name.
    mock = AsyncMock()
    monkeypatch.setattr(
        "app.modules.events.presentation.routers.evaluate_event_in_background",
        mock,
    )
    return mock


@pytest.fixture
def client(use_cases) -> Iterator[TestClient]:
    # No "with": the lifespan does not run, so no database is needed.
    app.dependency_overrides[get_event_use_cases] = lambda: use_cases
    app.dependency_overrides[_resolve_access_token_authentication] = (
        make_authentication(Role.ANALYST)
    )
    yield TestClient(app)
    app.dependency_overrides.clear()


# -------------------------
# POST /
# -------------------------


def test_create_returns_201_with_id_and_timestamp(client, use_cases, event):
    use_cases.create.return_value = event

    response = client.post(URL, json=VALID_PAYLOAD)

    assert response.status_code == HTTPStatus.CREATED
    assert data(response) == {
        "id": str(EVENT_ID),
        "timestamp": "2026-12-09T10:30:15.123000Z",
    }


def test_create_passes_payload_to_use_case(client, use_cases, event):
    use_cases.create.return_value = event

    client.post(URL, json=VALID_PAYLOAD)

    use_cases.create.assert_awaited_once()
    sent: Event = use_cases.create.call_args.args[0]
    assert sent.type is EventType.LOGIN_FAILED
    assert sent.user == "jdoe"
    assert sent.source_ip == IPv4Address("192.168.1.10")
    assert sent.country == "ES"
    assert sent.details == {"reason": "wrong_password"}


@pytest.mark.parametrize(
    "change",
    [
        {"type": "not_a_type"},
        {"user": None},
        {"source_ip": "999.1.1.1"},
        {"unknown_field": "x"},
    ],
    ids=["invalid_type", "missing_user", "invalid_ip", "extra_field"],
)
def test_create_invalid_payload_returns_422(client, use_cases, change):
    payload = {**VALID_PAYLOAD, **change}
    payload = {k: v for k, v in payload.items() if v is not None}

    response = client.post(URL, json=payload)

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    use_cases.create.assert_not_awaited()


def test_create_without_trailing_slash(client, use_cases, event):
    use_cases.create.return_value = event

    response = client.post(URL.rstrip("/"), json=VALID_PAYLOAD)

    assert response.status_code == HTTPStatus.CREATED


def test_create_runs_detection_in_background(client, use_cases, event, evaluate_event):
    use_cases.create.return_value = event

    client.post(URL, json=VALID_PAYLOAD)

    evaluate_event.assert_called_once_with(event)


# -------------------------
# GET /
# -------------------------


def test_get_all_returns_events_and_pagination(client, use_cases, event):
    use_cases.get_all.return_value = EventList(items=[event], total=1)

    response = client.get(URL)

    assert response.status_code == HTTPStatus.OK
    body = data(response)
    assert [e["id"] for e in body["events"]] == [str(EVENT_ID)]
    assert body["pagination"] == {
        "total": 1,
        "page": 1,
        "limit": 20,
        "total_pages": 1,
        "has_next": False,
        "has_prev": False,
    }


def test_get_all_without_filters_passes_defaults(client, use_cases):
    use_cases.get_all.return_value = EventList(items=[], total=0)

    client.get(URL)

    use_cases.get_all.assert_awaited_once_with(
        pagination=Pagination(page=1, per_page=20, sort_order=SortOrder.DESC),
        event_type=None,
        user=None,
        start_date=None,
        end_date=None,
    )


def test_get_all_passes_filters_to_use_case(client, use_cases):
    use_cases.get_all.return_value = EventList(items=[], total=0)

    client.get(
        URL,
        params={
            "type": "login_failed",
            "user": "jdoe",
            "start_date": "2026-12-01T00:00:00Z",
            "end_date": "2026-12-31T23:59:59Z",
            "page": 2,
            "limit": 50,
            "sort_order": "asc",
        },
    )

    kwargs = use_cases.get_all.call_args.kwargs
    assert kwargs["event_type"] is EventType.LOGIN_FAILED
    assert kwargs["user"] == "jdoe"
    assert kwargs["start_date"] == datetime(2026, 12, 1, tzinfo=UTC)
    assert kwargs["end_date"] == datetime(2026, 12, 31, 23, 59, 59, tzinfo=UTC)
    assert kwargs["pagination"] == Pagination(page=2, per_page=50)
    assert kwargs["pagination"].sort_order is SortOrder.ASC


def test_get_all_invalid_date_range_returns_422(client, use_cases):
    use_cases.get_all.side_effect = EventInvalidDateRangeException()

    response = client.get(
        URL,
        params={
            "start_date": "2026-12-31T00:00:00Z",
            "end_date": "2026-12-01T00:00:00Z",
        },
    )

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_get_all_invalid_query_returns_422(client, use_cases):
    response = client.get(URL, params={"type": "not_a_type"})

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    use_cases.get_all.assert_not_awaited()


# -------------------------
# GET /{id}
# -------------------------


def test_get_by_id_returns_event(client, use_cases, event):
    use_cases.get_by_id.return_value = event

    response = client.get(f"{URL}{EVENT_ID}/")

    assert response.status_code == HTTPStatus.OK
    use_cases.get_by_id.assert_awaited_once_with(EVENT_ID)
    assert data(response) == {
        "id": str(EVENT_ID),
        "type": "login_failed",
        "timestamp": "2026-12-09T10:30:15.123000Z",
        "user": "jdoe",
        "source_ip": "192.168.1.10",
        "country": "ES",
        "details": {"reason": "wrong_password"},
    }


def test_get_by_id_without_trailing_slash(client, use_cases, event):
    use_cases.get_by_id.return_value = event

    response = client.get(f"{URL}{EVENT_ID}")

    assert response.status_code == HTTPStatus.OK


def test_get_by_id_not_found_returns_404(client, use_cases):
    use_cases.get_by_id.side_effect = EventIdNotFoundException(event_id=str(EVENT_ID))

    response = client.get(f"{URL}{EVENT_ID}/")

    assert response.status_code == HTTPStatus.NOT_FOUND


def test_get_by_id_invalid_uuid_returns_422(client, use_cases):
    response = client.get(f"{URL}not-a-uuid/")

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    use_cases.get_by_id.assert_not_awaited()


# -------------------------
# Errors
# -------------------------


def test_unexpected_error_returns_500(client, use_cases):
    use_cases.get_by_id.side_effect = RuntimeError("connection lost")

    response = client.get(f"{URL}{EVENT_ID}/")

    assert response.status_code == HTTPStatus.INTERNAL_SERVER_ERROR


# -------------------------
# Permissions
# -------------------------


@pytest.mark.parametrize(
    ("method", "path"),
    [("post", URL), ("get", URL), ("get", f"{URL}{EVENT_ID}/")],
)
def test_without_cookies_returns_401(client, use_cases, method, path):
    # Real token resolver: only its database and cache dependencies are mocked.
    del app.dependency_overrides[_resolve_access_token_authentication]
    app.dependency_overrides[get_authentication_repository] = lambda: AsyncMock()
    app.dependency_overrides[get_authentication_cache] = lambda: AsyncMock()

    response = client.request(method, path, json=VALID_PAYLOAD)

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    use_cases.assert_not_called()


@pytest.mark.parametrize(
    ("method", "path"),
    [("post", URL), ("get", URL), ("get", f"{URL}{EVENT_ID}/")],
)
def test_viewer_returns_403(client, use_cases, method, path):
    app.dependency_overrides[_resolve_access_token_authentication] = (
        make_authentication(Role.VIEWER)
    )

    response = client.request(method, path, json=VALID_PAYLOAD)

    assert response.status_code == HTTPStatus.FORBIDDEN
    use_cases.create.assert_not_awaited()
    use_cases.get_all.assert_not_awaited()
    use_cases.get_by_id.assert_not_awaited()


def test_admin_can_access(client, use_cases, event):
    # Admin rules inherit the analyst ones, event paths included.
    app.dependency_overrides[_resolve_access_token_authentication] = (
        make_authentication(Role.ADMIN)
    )
    use_cases.get_by_id.return_value = event

    response = client.get(f"{URL}{EVENT_ID}/")

    assert response.status_code == HTTPStatus.OK
