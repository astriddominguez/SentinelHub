from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from http import HTTPStatus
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
from app.modules.alert.application.exceptions import (
    AlertAssigneeNotFoundException,
    AlertIdNotFoundException,
    AlertInvalidDateRangeException,
    AlertStateConflictException,
)
from app.modules.alert.domain.entities import (
    Alert,
    AlertList,
    InvalidAlertStatusTransition,
)
from app.modules.alert.domain.enums import AlertSeverity, AlertStatus
from app.modules.alert.presentation.dependencies import (
    get_alert_use_cases,
    get_update_alert,
)
from app.modules.authentication.domain.entities import (
    AccessToken,
    Authentication,
    RefreshToken,
)
from app.modules.shared.domain.entities import Pagination
from app.modules.shared.domain.enums import Role, SortOrder
from app.modules.user.domain.entities import User

URL = "/api/v1/alert/"
ALERT_ID = UUID("4e4ede68-8444-4e82-8ed8-73889f43253b")
ANALYST_ID = UUID("3f2504e0-4f89-11d3-9a0c-0305e82c3301")
# The user who is logged in (the one who makes the changes)
USER_ID = UUID("9b7c1e2a-5d3f-4a8b-9c6e-1f2a3b4c5d6e")
TIMESTAMP = datetime(2026, 12, 9, 10, 30, 15, 123000, tzinfo=UTC)


# -------------------------
# Helpers and fixtures
# -------------------------


def make_authentication(role: Role) -> Callable[[], Authentication]:
    # Replaces the token resolver, so authenticate_user still runs for real
    # and checks both the role and the path rules in settings.
    def resolver() -> Authentication:
        return Authentication(
            user=User(id=USER_ID, email=f"{role.value}@example.com", role=role),
            refresh_token=RefreshToken(access_token=AccessToken(permission=role)),
        )

    return resolver


def data(response: Response) -> dict[str, Any]:
    # ResponseFormattingMiddleware wraps every body in {code, ..., details}.
    body: dict[str, Any] = response.json()["details"]["data"]
    return body


@pytest.fixture
def alert() -> Alert:
    return Alert(
        id=ALERT_ID,
        created_at=TIMESTAMP,
        updated_at=TIMESTAMP,
        rule="brute_force",
        severity=AlertSeverity.HIGH,
        status=AlertStatus.NEW,
        subject="jdoe",
        event_ids=[],
    )


@pytest.fixture
def use_cases() -> AsyncMock:
    return AsyncMock()


@pytest.fixture
def update_alert() -> AsyncMock:
    return AsyncMock()


@pytest.fixture
def client(use_cases, update_alert) -> Iterator[TestClient]:
    # No "with": the lifespan does not run, so no database is needed.
    app.dependency_overrides[get_alert_use_cases] = lambda: use_cases
    app.dependency_overrides[get_update_alert] = lambda: update_alert
    app.dependency_overrides[_resolve_access_token_authentication] = (
        make_authentication(Role.VIEWER)
    )
    yield TestClient(app)
    app.dependency_overrides.clear()


# -------------------------
# GET /
# -------------------------


def test_get_all_returns_alerts_and_pagination(client, use_cases, alert):
    use_cases.get_all.return_value = AlertList(items=[alert], total=1)

    response = client.get(URL)

    assert response.status_code == HTTPStatus.OK
    body = data(response)
    assert [e["id"] for e in body["alerts"]] == [str(ALERT_ID)]
    assert body["pagination"] == {
        "total": 1,
        "page": 1,
        "limit": 20,
        "total_pages": 1,
        "has_next": False,
        "has_prev": False,
    }


def test_get_all_without_filters_passes_defaults(client, use_cases):
    use_cases.get_all.return_value = AlertList(items=[], total=0)

    client.get(URL)

    use_cases.get_all.assert_awaited_once_with(
        pagination=Pagination(page=1, per_page=20, sort_order=SortOrder.DESC),
        status=None,
        severity=None,
        assigned_to=None,
        start_date=None,
        end_date=None,
    )


def test_get_all_passes_filters_to_use_case(client, use_cases):
    use_cases.get_all.return_value = AlertList(items=[], total=0)

    client.get(
        URL,
        params={
            "status": "in_review",
            "severity": "critical",
            "assigned_to": str(ANALYST_ID),
            "start_date": "2026-12-01T00:00:00Z",
            "end_date": "2026-12-31T23:59:59Z",
            "page": 2,
            "limit": 50,
            "sort_order": "asc",
        },
    )

    kwargs = use_cases.get_all.call_args.kwargs
    assert kwargs["status"] is AlertStatus.IN_REVIEW
    assert kwargs["severity"] is AlertSeverity.CRITICAL
    assert kwargs["assigned_to"] == ANALYST_ID
    assert kwargs["start_date"] == datetime(2026, 12, 1, tzinfo=UTC)
    assert kwargs["end_date"] == datetime(2026, 12, 31, 23, 59, 59, tzinfo=UTC)
    assert kwargs["pagination"] == Pagination(page=2, per_page=50)
    assert kwargs["pagination"].sort_order is SortOrder.ASC


def test_get_all_invalid_date_range_returns_422(client, use_cases):
    use_cases.get_all.side_effect = AlertInvalidDateRangeException()

    response = client.get(
        URL,
        params={
            "start_date": "2026-12-31T00:00:00Z",
            "end_date": "2026-12-01T00:00:00Z",
        },
    )

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


@pytest.mark.parametrize(
    "params",
    [
        {"status": "not_a_status"},
        {"severity": "not_a_severity"},
        {"assigned_to": "not-a-uuid"},
        {"page": 0},
    ],
    ids=["invalid_status", "invalid_severity", "invalid_assigned_to", "invalid_page"],
)
def test_get_all_invalid_query_returns_422(client, use_cases, params):
    response = client.get(URL, params=params)

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    use_cases.get_all.assert_not_awaited()


# -------------------------
# GET /{id}
# -------------------------


def test_get_by_id_returns_alert(client, use_cases, alert):
    use_cases.get_by_id.return_value = alert

    response = client.get(f"{URL}{ALERT_ID}/")

    assert response.status_code == HTTPStatus.OK
    use_cases.get_by_id.assert_awaited_once_with(ALERT_ID)
    assert data(response) == {
        "id": str(ALERT_ID),
        "created_at": "2026-12-09T10:30:15.123000Z",
        "updated_at": "2026-12-09T10:30:15.123000Z",
        "rule": "brute_force",
        "severity": "high",
        "status": "new",
        "subject": "jdoe",
        "event_ids": [],
        "assigned_to": None,
        "incident_id": None,
    }


def test_get_by_id_without_trailing_slash(client, use_cases, alert):
    use_cases.get_by_id.return_value = alert

    response = client.get(f"{URL}{ALERT_ID}")

    assert response.status_code == HTTPStatus.OK


def test_get_by_id_not_found_returns_404(client, use_cases):
    use_cases.get_by_id.side_effect = AlertIdNotFoundException(alert_id=str(ALERT_ID))

    response = client.get(f"{URL}{ALERT_ID}/")

    assert response.status_code == HTTPStatus.NOT_FOUND


def test_get_by_id_invalid_uuid_returns_422(client, use_cases):
    response = client.get(f"{URL}not-a-uuid/")

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    use_cases.get_by_id.assert_not_awaited()


# -------------------------
# PATCH /{id}
# -------------------------


def test_update_returns_updated_alert(client, update_alert, alert):
    app.dependency_overrides[_resolve_access_token_authentication] = (
        make_authentication(Role.ANALYST)
    )
    update_alert.update.return_value = alert

    response = client.patch(f"{URL}{ALERT_ID}/", json={"status": "in_review"})

    assert response.status_code == HTTPStatus.OK
    assert data(response)["id"] == str(ALERT_ID)
    # The router passes the logged in user as the one who made the change
    update_alert.update.assert_awaited_once_with(
        alert_id=ALERT_ID,
        status=AlertStatus.IN_REVIEW,
        assigned_to=None,
        performed_by=USER_ID,
    )


def as_role(role: Role) -> None:
    app.dependency_overrides[_resolve_access_token_authentication] = (
        make_authentication(role)
    )


@pytest.mark.parametrize("role", [Role.ANALYST, Role.ADMIN])
def test_analysts_and_admins_can_update(client, update_alert, alert, role):
    as_role(role)
    update_alert.update.return_value = alert

    response = client.patch(f"{URL}{ALERT_ID}/", json={"status": "in_review"})

    assert response.status_code == HTTPStatus.OK


def test_viewer_cannot_update(client, update_alert):
    # RETO: a viewer can see alerts, but not change them. The client logs in as
    # a viewer by default. Security stops the request before the use case.
    response = client.patch(f"{URL}{ALERT_ID}/", json={"status": "in_review"})

    assert response.status_code == HTTPStatus.FORBIDDEN
    update_alert.update.assert_not_awaited()


def test_update_without_cookies_returns_401(client, update_alert):
    del app.dependency_overrides[_resolve_access_token_authentication]
    app.dependency_overrides[get_authentication_repository] = lambda: AsyncMock()
    app.dependency_overrides[get_authentication_cache] = lambda: AsyncMock()

    response = client.patch(f"{URL}{ALERT_ID}/", json={"status": "in_review"})

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    update_alert.update.assert_not_awaited()


def test_update_without_trailing_slash(client, update_alert, alert):
    as_role(Role.ANALYST)
    update_alert.update.return_value = alert

    response = client.patch(f"{URL}{ALERT_ID}", json={"status": "in_review"})

    assert response.status_code == HTTPStatus.OK


def test_update_passes_the_assignee(client, update_alert, alert):
    as_role(Role.ANALYST)
    update_alert.update.return_value = alert

    client.patch(f"{URL}{ALERT_ID}/", json={"assigned_to": str(ANALYST_ID)})

    update_alert.update.assert_awaited_once_with(
        alert_id=ALERT_ID,
        status=None,
        assigned_to=ANALYST_ID,
        performed_by=USER_ID,
    )


def test_update_not_found_returns_404(client, update_alert):
    as_role(Role.ANALYST)
    update_alert.update.side_effect = AlertIdNotFoundException(str(ALERT_ID))

    response = client.patch(f"{URL}{ALERT_ID}/", json={"status": "in_review"})

    assert response.status_code == HTTPStatus.NOT_FOUND


def test_update_invalid_transition_returns_409(client, update_alert):
    # RETO: an invalid status change returns 409 with a clear message
    as_role(Role.ANALYST)
    update_alert.update.side_effect = AlertStateConflictException(
        InvalidAlertStatusTransition(current=AlertStatus.RESOLVED, new=AlertStatus.NEW)
    )

    response = client.patch(f"{URL}{ALERT_ID}/", json={"status": "new"})

    assert response.status_code == HTTPStatus.CONFLICT
    assert data(response) == {
        "errors": ["Alert status can't change from 'resolved' to 'new'."]
    }


def test_update_unknown_assignee_returns_422(client, update_alert):
    as_role(Role.ANALYST)
    update_alert.update.side_effect = AlertAssigneeNotFoundException(str(ANALYST_ID))

    response = client.patch(f"{URL}{ALERT_ID}/", json={"assigned_to": str(ANALYST_ID)})

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


@pytest.mark.parametrize(
    "body",
    [
        {},  # nothing to change
        {"status": None, "assigned_to": None},  # nothing to change either
        {"status": "closed"},  # not an alert status
        {"assigned_to": "not-a-uuid"},
        {"status": "in_review", "severity": "low"},  # extra fields are rejected
    ],
)
def test_update_invalid_body_returns_422(client, update_alert, body):
    # Pydantic rejects these before the use case is called
    as_role(Role.ANALYST)

    response = client.patch(f"{URL}{ALERT_ID}/", json=body)

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    update_alert.update.assert_not_awaited()


def test_update_invalid_uuid_returns_422(client, update_alert):
    as_role(Role.ANALYST)

    response = client.patch(f"{URL}not-a-uuid/", json={"status": "in_review"})

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    update_alert.update.assert_not_awaited()


def test_update_unexpected_error_returns_500(client, update_alert):
    as_role(Role.ANALYST)
    update_alert.update.side_effect = RuntimeError("connection lost")

    response = client.patch(f"{URL}{ALERT_ID}/", json={"status": "in_review"})

    assert response.status_code == HTTPStatus.INTERNAL_SERVER_ERROR


# -------------------------
# Errors
# -------------------------


def test_unexpected_error_returns_500(client, use_cases):
    use_cases.get_by_id.side_effect = RuntimeError("connection lost")

    response = client.get(f"{URL}{ALERT_ID}/")

    assert response.status_code == HTTPStatus.INTERNAL_SERVER_ERROR


# -------------------------
# Permissions
# -------------------------


@pytest.mark.parametrize(
    ("method", "path"),
    [("get", URL), ("get", f"{URL}{ALERT_ID}/")],
)
def test_without_cookies_returns_401(client, use_cases, method, path):
    # Real token resolver: only its database and cache dependencies are mocked.
    del app.dependency_overrides[_resolve_access_token_authentication]
    app.dependency_overrides[get_authentication_repository] = lambda: AsyncMock()
    app.dependency_overrides[get_authentication_cache] = lambda: AsyncMock()

    response = client.request(method, path)

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    use_cases.assert_not_called()


@pytest.mark.parametrize("role", [Role.VIEWER, Role.ANALYST, Role.ADMIN])
def test_every_role_can_read(client, use_cases, alert, role):
    # RETO: a viewer can see alerts. Analyst and admin rules inherit the viewer
    # ones, so every role can read both endpoints.
    app.dependency_overrides[_resolve_access_token_authentication] = (
        make_authentication(role)
    )
    use_cases.get_all.return_value = AlertList(items=[alert], total=1)
    use_cases.get_by_id.return_value = alert

    assert client.get(URL).status_code == HTTPStatus.OK
    assert client.get(f"{URL}{ALERT_ID}/").status_code == HTTPStatus.OK
