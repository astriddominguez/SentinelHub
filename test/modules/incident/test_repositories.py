from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.incident.application.exceptions import IncidentException
from app.modules.incident.domain.entities import Incident
from app.modules.incident.domain.enums import IncidentStatus
from app.modules.incident.infrastructure.models import IncidentModel
from app.modules.incident.infrastructure.repositories import (
    PostgresIncidentRepository,
)
from app.modules.shared.domain.entities import Pagination
from app.modules.shared.domain.enums import SortOrder
from test.factories import make_user_async

pytestmark = pytest.mark.anyio

# -------------------------
# Fixtures
# -------------------------


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def repository(async_db_session: AsyncSession) -> PostgresIncidentRepository:
    return PostgresIncidentRepository(session=async_db_session)


@pytest.fixture
async def user_id(async_db_session: AsyncSession):
    # created_by is a foreign key to users: the user must exist
    user = await make_user_async(async_db_session)
    return user.id


def make_incident(created_by, **overrides: Any) -> Incident:
    data: dict[str, Any] = {
        "title": "Brute force against jdoe",
        "description": "Several failed logins followed by a success.",
        "created_by": created_by,
    }
    data.update(overrides)
    return Incident(**data)


# -------------------------
# create
# -------------------------


async def test_create_returns_incident_with_database_fields(repository, user_id):
    created = await repository.create(make_incident(user_id))

    # Filled by PostgreSQL
    assert created.id is not None
    assert created.created_at is not None
    assert created.updated_at is not None
    assert created.status is IncidentStatus.OPEN
    # Kept as given
    assert created.title == "Brute force against jdoe"
    assert created.description == "Several failed logins followed by a success."
    assert created.created_by == user_id


async def test_create_without_description(repository, user_id):
    created = await repository.create(make_incident(user_id, description=None))

    assert created.description is None


async def test_create_with_unknown_user_raises_incident_exception(repository):
    with pytest.raises(IncidentException):
        await repository.create(make_incident(uuid4()))


# -------------------------
# get_by_id
# -------------------------


async def test_get_by_id_returns_incident(repository, user_id):
    created = await repository.create(make_incident(user_id))

    found = await repository.get_by_id(created.id)

    assert found == created
    assert found.title == created.title


async def test_get_by_id_unknown_returns_none(repository):
    assert await repository.get_by_id(uuid4()) is None


async def test_get_by_id_inactive_returns_none(repository, user_id, async_db_session):
    created = await repository.create(make_incident(user_id))
    model = await async_db_session.get(IncidentModel, created.id)
    model.is_active = False
    await async_db_session.flush()

    assert await repository.get_by_id(created.id) is None


# -------------------------
# get_filtered
# -------------------------


async def store(
    repository: PostgresIncidentRepository,
    user_id: UUID,
    minutes_ago: int,
    **overrides: Any,
) -> Incident:
    # Fixed created_at, so the order is stable
    created_at = datetime(2026, 12, 20, 12, 0, tzinfo=UTC) - timedelta(
        minutes=minutes_ago
    )
    return await repository.create(
        make_incident(user_id, created_at=created_at, **overrides)
    )


async def test_get_filtered_without_filters_returns_all(repository, user_id):
    first = await store(repository, user_id, minutes_ago=2)
    second = await store(repository, user_id, minutes_ago=1)

    result = await repository.get_filtered(pagination=Pagination())

    assert result.total == 2
    # DESC by default: newest first
    assert [i.id for i in result.items] == [second.id, first.id]


async def test_get_filtered_by_status(repository, user_id):
    closed = await store(
        repository, user_id, minutes_ago=1, status=IncidentStatus.CLOSED
    )
    await store(repository, user_id, minutes_ago=2)

    result = await repository.get_filtered(
        pagination=Pagination(), status=IncidentStatus.CLOSED
    )

    assert result.total == 1
    assert [i.id for i in result.items] == [closed.id]


async def test_get_filtered_ascending(repository, user_id):
    first = await store(repository, user_id, minutes_ago=2)
    second = await store(repository, user_id, minutes_ago=1)

    result = await repository.get_filtered(
        pagination=Pagination(sort_order=SortOrder.ASC)
    )

    assert [i.id for i in result.items] == [first.id, second.id]


async def test_get_filtered_paginates(repository, user_id):
    newest = await store(repository, user_id, minutes_ago=1)
    await store(repository, user_id, minutes_ago=2)
    oldest = await store(repository, user_id, minutes_ago=3)

    page_1 = await repository.get_filtered(pagination=Pagination(page=1, per_page=2))
    page_2 = await repository.get_filtered(pagination=Pagination(page=2, per_page=2))

    assert page_1.items[0].id == newest.id
    assert len(page_1.items) == 2
    assert [i.id for i in page_2.items] == [oldest.id]
    assert page_1.total == page_2.total == 3


async def test_get_filtered_page_past_the_end_keeps_total(repository, user_id):
    await store(repository, user_id, minutes_ago=1)

    result = await repository.get_filtered(pagination=Pagination(page=5))

    assert result.items == []
    assert result.total == 1


async def test_get_filtered_without_results(repository):
    result = await repository.get_filtered(pagination=Pagination())

    assert result.items == []
    assert result.total == 0
