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
from app.modules.alert.domain.entities import InvalidAlertGrouping
from app.modules.authentication.domain.entities import (
    AccessToken,
    Authentication,
    RefreshToken,
)
from app.modules.incident.application.exceptions import (
    IncidentAlertConflictException,
    IncidentAlertNotFoundException,
    IncidentException,
    IncidentIdNotFoundException,
)
from app.modules.incident.domain.entities import Incident, IncidentList
from app.modules.incident.domain.enums import IncidentStatus
from app.modules.incident.presentation.dependencies import (
    get_create_incident,
    get_incident_use_cases,
)
from app.modules.shared.domain.entities import Pagination
from app.modules.shared.domain.enums import Role, SortOrder
from app.modules.user.domain.entities import User

URL = "/api/v1/incident/"
INCIDENT_ID = UUID("5d1c2b3a-4e5f-4a6b-9c7d-0e1f2a3b4c5d")
ALERT_ID = UUID("4e4ede68-8444-4e82-8ed8-73889f43253b")
USER_ID = UUID("9b7c1e2a-5d3f-4a8b-9c6e-1f2a3b4c5d6e")
TIMESTAMP = datetime(2026, 12, 9, 10, 30, 15, 123000, tzinfo=UTC)
BODY = {"title": "Brute force", "description": "Details", "alert_ids": [str(ALERT_ID)]}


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


def data(response: Response) -> Any:
    # ResponseFormattingMiddleware wraps every body in {code, ..., details}.
    return response.json()["details"]["data"]


@pytest.fixture
def incident() -> Incident:
    return Incident(
        id=INCIDENT_ID,
        created_at=TIMESTAMP,
        updated_at=TIMESTAMP,
        title="Brute force",
        description="Details",
        created_by=USER_ID,
    )


@pytest.fixture
def use_cases() -> AsyncMock:
    return AsyncMock()


@pytest.fixture
def create_incident() -> AsyncMock:
    return AsyncMock()


@pytest.fixture
def client(use_cases, create_incident) -> Iterator[TestClient]:
    # No "with": the lifespan does not run, so no database is needed.
    # Logged in as analyst by default: the lowest role that can create.
    app.dependency_overrides[get_incident_use_cases] = lambda: use_cases
    app.dependency_overrides[get_create_incident] = lambda: create_incident
    as_role(Role.ANALYST)
    yield TestClient(app)
    app.dependency_overrides.clear()


EXPECTED_INCIDENT = {
    "id": str(INCIDENT_ID),
    "created_at": "2026-12-09T10:30:15.123000Z",
    "updated_at": "2026-12-09T10:30:15.123000Z",
    "title": "Brute force",
    "description": "Details",
    "status": "open",
    "created_by": str(USER_ID),
}


# -------------------------
# POST /
# -------------------------


def test_create_returns_201_with_incident(client, create_incident, incident):
    create_incident.create.return_value = incident

    response = client.post(URL, json=BODY)

    assert response.status_code == HTTPStatus.CREATED
    assert data(response) == EXPECTED_INCIDENT
    create_incident.create.assert_awaited_once_with(
        title="Brute force",
        description="Details",
        alert_ids=[ALERT_ID],
        performed_by=USER_ID,
    )


def test_create_without_optional_fields(client, create_incident, incident):
    create_incident.create.return_value = incident

    response = client.post(URL, json={"title": "Brute force"})

    assert response.status_code == HTTPStatus.CREATED
    create_incident.create.assert_awaited_once_with(
        title="Brute force", description=None, alert_ids=[], performed_by=USER_ID
    )


def test_create_without_trailing_slash(client, create_incident, incident):
    create_incident.create.return_value = incident

    response = client.post(URL.rstrip("/"), json=BODY)

    assert response.status_code == HTTPStatus.CREATED


def test_admin_can_create(client, create_incident, incident):
    as_role(Role.ADMIN)
    create_incident.create.return_value = incident

    response = client.post(URL, json=BODY)

    assert response.status_code == HTTPStatus.CREATED


def test_viewer_cannot_create(client, create_incident):
    # RETO: a viewer can read, but not change
    as_role(Role.VIEWER)

    response = client.post(URL, json=BODY)

    assert response.status_code == HTTPStatus.FORBIDDEN
    create_incident.create.assert_not_awaited()


def test_create_with_unknown_alert_returns_422(client, create_incident):
    create_incident.create.side_effect = IncidentAlertNotFoundException(
        alert_id=str(ALERT_ID)
    )

    response = client.post(URL, json=BODY)

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert data(response)["errors"] == [
        f"Alert with identifier '{ALERT_ID}' not found."
    ]


def test_create_with_alert_in_another_incident_returns_409(client, create_incident):
    error = InvalidAlertGrouping(f"Alert already belongs to incident '{INCIDENT_ID}'.")
    create_incident.create.side_effect = IncidentAlertConflictException(error)

    response = client.post(URL, json=BODY)

    assert response.status_code == HTTPStatus.CONFLICT
    assert data(response)["errors"] == [error.message]


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"title": "ab"},
        {"title": "   ab   "},
        {"title": "a" * 256},
        {"title": "Brute force", "description": "a" * 10001},
        {"title": "Brute force", "alert_ids": ["not-a-uuid"]},
        {"title": "Brute force", "alert_ids": [str(ALERT_ID)] * 101},
        {"title": "Brute force", "status": "closed"},
    ],
    ids=[
        "empty",
        "short_title",
        "short_title_after_strip",
        "long_title",
        "long_description",
        "invalid_alert_id",
        "too_many_alerts",
        "extra_field",
    ],
)
def test_create_invalid_body_returns_422(client, create_incident, body):
    response = client.post(URL, json=body)

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    create_incident.create.assert_not_awaited()


def test_create_unexpected_error_returns_500(client, create_incident):
    create_incident.create.side_effect = IncidentException()

    response = client.post(URL, json=BODY)

    assert response.status_code == HTTPStatus.INTERNAL_SERVER_ERROR


# -------------------------
# GET /
# -------------------------


def test_get_all_returns_incidents_and_pagination(client, use_cases, incident):
    use_cases.get_all.return_value = IncidentList(items=[incident], total=1)

    response = client.get(URL)

    assert response.status_code == HTTPStatus.OK
    body = data(response)
    assert body["incidents"] == [EXPECTED_INCIDENT]
    assert body["pagination"] == {
        "total": 1,
        "page": 1,
        "limit": 20,
        "total_pages": 1,
        "has_next": False,
        "has_prev": False,
    }
    use_cases.get_all.assert_awaited_once_with(
        pagination=Pagination(page=1, per_page=20, sort_order=SortOrder.DESC),
        status=None,
    )


def test_get_all_passes_filters_to_use_case(client, use_cases):
    use_cases.get_all.return_value = IncidentList(items=[], total=0)

    client.get(
        URL, params={"status": "closed", "page": 2, "limit": 50, "sort_order": "asc"}
    )

    kwargs = use_cases.get_all.call_args.kwargs
    assert kwargs["status"] is IncidentStatus.CLOSED
    assert kwargs["pagination"] == Pagination(page=2, per_page=50)
    assert kwargs["pagination"].sort_order is SortOrder.ASC


@pytest.mark.parametrize("params", [{"status": "not_a_status"}, {"page": 0}])
def test_get_all_invalid_query_returns_422(client, use_cases, params):
    response = client.get(URL, params=params)

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    use_cases.get_all.assert_not_awaited()


# -------------------------
# GET /{id}
# -------------------------


def test_get_by_id_returns_incident(client, use_cases, incident):
    use_cases.get_by_id.return_value = incident

    response = client.get(f"{URL}{INCIDENT_ID}/")

    assert response.status_code == HTTPStatus.OK
    assert data(response) == EXPECTED_INCIDENT
    use_cases.get_by_id.assert_awaited_once_with(INCIDENT_ID)


def test_get_by_id_not_found_returns_404(client, use_cases):
    use_cases.get_by_id.side_effect = IncidentIdNotFoundException(
        incident_id=str(INCIDENT_ID)
    )

    response = client.get(f"{URL}{INCIDENT_ID}/")

    assert response.status_code == HTTPStatus.NOT_FOUND


def test_get_by_id_invalid_uuid_returns_422(client, use_cases):
    response = client.get(f"{URL}not-a-uuid/")

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    use_cases.get_by_id.assert_not_awaited()


# -------------------------
# Permissions
# -------------------------


@pytest.mark.parametrize("role", [Role.VIEWER, Role.ANALYST, Role.ADMIN])
@pytest.mark.parametrize("path", [URL, f"{URL}{INCIDENT_ID}/"])
def test_every_role_can_read(client, use_cases, incident, role, path):
    as_role(role)
    use_cases.get_all.return_value = IncidentList(items=[incident], total=1)
    use_cases.get_by_id.return_value = incident

    response = client.get(path)

    assert response.status_code == HTTPStatus.OK


@pytest.mark.parametrize(
    ("method", "path"),
    [("get", URL), ("get", f"{URL}{INCIDENT_ID}/"), ("post", URL)],
)
def test_without_cookies_returns_401(client, use_cases, create_incident, method, path):
    # Real token resolver: only its database and cache dependencies are mocked.
    del app.dependency_overrides[_resolve_access_token_authentication]
    app.dependency_overrides[get_authentication_repository] = lambda: AsyncMock()
    app.dependency_overrides[get_authentication_cache] = lambda: AsyncMock()

    response = client.request(method, path, json=BODY)

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    use_cases.assert_not_called()
    create_incident.create.assert_not_awaited()
