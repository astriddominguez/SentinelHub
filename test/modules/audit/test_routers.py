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
from app.modules.audit.application.exceptions import (
    AuditException,
    AuditInvalidDateRangeException,
)
from app.modules.audit.domain.entities import AuditLog, AuditLogList
from app.modules.audit.domain.enums import AuditAction, AuditEntity
from app.modules.audit.presentation.dependencies import get_audit_use_cases
from app.modules.authentication.domain.entities import (
    AccessToken,
    Authentication,
    RefreshToken,
)
from app.modules.shared.domain.entities import Pagination
from app.modules.shared.domain.enums import Role, SortOrder
from app.modules.user.domain.entities import User

URL = "/api/v1/audit/"
AUDIT_LOG_ID = UUID("8a1b2c3d-4e5f-4a6b-9c7d-0e1f2a3b4c5d")
ALERT_ID = "4e4ede68-8444-4e82-8ed8-73889f43253b"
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


def as_role(role: Role) -> None:
    app.dependency_overrides[_resolve_access_token_authentication] = (
        make_authentication(role)
    )


def data(response: Response) -> dict[str, Any]:
    # ResponseFormattingMiddleware wraps every body in {code, ..., details}.
    body: dict[str, Any] = response.json()["details"]["data"]
    return body


@pytest.fixture
def audit_log() -> AuditLog:
    return AuditLog(
        id=AUDIT_LOG_ID,
        created_at=TIMESTAMP,
        user_id=USER_ID,
        action=AuditAction.ALERT_STATUS_CHANGED,
        entity=AuditEntity.ALERT,
        entity_id=ALERT_ID,
        old_value={"status": "new"},
        new_value={"status": "in_review"},
    )


@pytest.fixture
def use_cases() -> AsyncMock:
    return AsyncMock()


@pytest.fixture
def client(use_cases) -> Iterator[TestClient]:
    # No "with": the lifespan does not run, so no database is needed.
    # Logged in as admin by default: the only role that can read the audit log.
    app.dependency_overrides[get_audit_use_cases] = lambda: use_cases
    as_role(Role.ADMIN)
    yield TestClient(app)
    app.dependency_overrides.clear()


# -------------------------
# GET /
# -------------------------


def test_get_all_returns_audit_logs_and_pagination(client, use_cases, audit_log):
    use_cases.get_all.return_value = AuditLogList(items=[audit_log], total=1)

    response = client.get(URL)

    assert response.status_code == HTTPStatus.OK
    body = data(response)
    assert body["audit_logs"] == [
        {
            "id": str(AUDIT_LOG_ID),
            "created_at": "2026-12-09T10:30:15.123000Z",
            "user_id": str(USER_ID),
            "action": "alert.status_changed",
            "entity": "alert",
            "entity_id": ALERT_ID,
            "old_value": {"status": "new"},
            "new_value": {"status": "in_review"},
        }
    ]
    assert body["pagination"] == {
        "total": 1,
        "page": 1,
        "limit": 20,
        "total_pages": 1,
        "has_next": False,
        "has_prev": False,
    }


def test_get_all_without_filters_passes_defaults(client, use_cases):
    use_cases.get_all.return_value = AuditLogList(items=[], total=0)

    client.get(URL)

    use_cases.get_all.assert_awaited_once_with(
        pagination=Pagination(page=1, per_page=20, sort_order=SortOrder.DESC),
        user_id=None,
        action=None,
        entity=None,
        entity_id=None,
        start_date=None,
        end_date=None,
    )


def test_get_all_passes_filters_to_use_case(client, use_cases):
    use_cases.get_all.return_value = AuditLogList(items=[], total=0)

    client.get(
        URL,
        params={
            "user_id": str(USER_ID),
            "action": "alert.assigned",
            "entity": "alert",
            "entity_id": ALERT_ID,
            "start_date": "2026-12-01T00:00:00Z",
            "end_date": "2026-12-31T23:59:59",
            "page": 2,
            "limit": 50,
            "sort_order": "asc",
        },
    )

    kwargs = use_cases.get_all.call_args.kwargs
    assert kwargs["user_id"] == USER_ID
    assert kwargs["action"] is AuditAction.ALERT_ASSIGNED
    assert kwargs["entity"] is AuditEntity.ALERT
    assert kwargs["entity_id"] == ALERT_ID
    assert kwargs["start_date"] == datetime(2026, 12, 1, tzinfo=UTC)
    # Without a time zone it is read as UTC
    assert kwargs["end_date"] == datetime(2026, 12, 31, 23, 59, 59, tzinfo=UTC)
    assert kwargs["pagination"] == Pagination(page=2, per_page=50)
    assert kwargs["pagination"].sort_order is SortOrder.ASC


def test_get_all_without_trailing_slash(client, use_cases):
    use_cases.get_all.return_value = AuditLogList(items=[], total=0)

    response = client.get(URL.rstrip("/"))

    assert response.status_code == HTTPStatus.OK


def test_get_all_invalid_date_range_returns_422(client, use_cases):
    use_cases.get_all.side_effect = AuditInvalidDateRangeException()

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
        {"user_id": "not-a-uuid"},
        {"action": "not_an_action"},
        {"entity": "not_an_entity"},
        {"start_date": "not-a-date"},
        {"page": 0},
    ],
    ids=[
        "invalid_user_id",
        "invalid_action",
        "invalid_entity",
        "invalid_date",
        "invalid_page",
    ],
)
def test_get_all_invalid_query_returns_422(client, use_cases, params):
    response = client.get(URL, params=params)

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    use_cases.get_all.assert_not_awaited()


def test_get_all_unexpected_error_returns_500(client, use_cases):
    use_cases.get_all.side_effect = AuditException()

    response = client.get(URL)

    assert response.status_code == HTTPStatus.INTERNAL_SERVER_ERROR


# -------------------------
# Permissions
# -------------------------


@pytest.mark.parametrize("role", [Role.VIEWER, Role.ANALYST])
def test_viewers_and_analysts_get_403(client, use_cases, role):
    # RETO: only admins can read the audit log.
    as_role(role)

    response = client.get(URL)

    assert response.status_code == HTTPStatus.FORBIDDEN
    use_cases.get_all.assert_not_awaited()


def test_without_cookies_returns_401(client, use_cases):
    # Real token resolver: only its database and cache dependencies are mocked.
    del app.dependency_overrides[_resolve_access_token_authentication]
    app.dependency_overrides[get_authentication_repository] = lambda: AsyncMock()
    app.dependency_overrides[get_authentication_cache] = lambda: AsyncMock()

    response = client.get(URL)

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    use_cases.get_all.assert_not_awaited()
