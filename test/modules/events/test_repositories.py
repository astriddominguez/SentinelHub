from collections.abc import AsyncIterator, Iterator
from datetime import UTC, datetime, timedelta
from ipaddress import IPv4Address
from typing import Any
from uuid import uuid4

import pytest
from pymongo import AsyncMongoClient
from pymongo.asynchronous.collection import AsyncCollection
from testcontainers.community.mongodb import MongoDbContainer

from app.core.mongo import MongoDocument
from app.modules.events.domain.entities import Event
from app.modules.events.domain.enums import EventType
from app.modules.events.infrastructure.repositories import MongoEventRepository
from app.modules.shared.domain.entities import Pagination
from app.modules.shared.domain.enums import SortOrder

# Same image as test/core/test_mongo.py.
MONGO_IMAGE = "mongo:9.0.8"
# Whole seconds: BSON dates keep only milliseconds, so stored and original
# timestamps compare equal.
NOW = datetime(2026, 12, 9, 12, 0, 0, tzinfo=UTC)

pytestmark = pytest.mark.anyio

# -------------------------
# Fixtures
# -------------------------


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(scope="module")
def mongo_container() -> Iterator[MongoDbContainer]:
    # A throwaway MongoDB in Docker, started once for this file.
    with MongoDbContainer(MONGO_IMAGE, username="root", password="root") as container:
        yield container


@pytest.fixture
async def collection(
    mongo_container: MongoDbContainer,
) -> AsyncIterator[AsyncCollection[MongoDocument]]:
    # tz_aware=True, like the application client in app/core/mongo.py.
    client: AsyncMongoClient[MongoDocument] = AsyncMongoClient(
        mongo_container.get_connection_url(), tz_aware=True
    )
    collection = client["sentinelhub_test"]["events"]
    try:
        yield collection
    finally:
        # Every test starts with an empty collection.
        await collection.drop()
        await client.close()


@pytest.fixture
def repository(collection: AsyncCollection[MongoDocument]) -> MongoEventRepository:
    return MongoEventRepository(collection=collection)


def make_event(**overrides: Any) -> Event:
    data: dict[str, Any] = {
        "type": EventType.LOGIN_FAILED,
        "timestamp": NOW,
        "user": "astriddominguez",
        "source_ip": IPv4Address("192.168.1.10"),
        "country": "ES",
        "details": {"reason": "wrong_password"},
    }
    return Event(**(data | overrides))


# -------------------------
# create / get_by_id
# -------------------------


async def test_create_returns_the_event(repository):
    event = make_event()

    assert await repository.create(event) == event


async def test_create_then_get_by_id_returns_the_same_event(repository):
    event = make_event()
    await repository.create(event)

    assert await repository.get_by_id(event.id) == event


async def test_create_keeps_microseconds_out_of_the_stored_timestamp(repository):
    event = make_event(timestamp=NOW.replace(microsecond=123456))

    created = await repository.create(event)
    found = await repository.get_by_id(event.id)

    assert created.timestamp == NOW.replace(microsecond=123000)
    assert found == created


async def test_get_by_id_returns_none_when_missing(repository):
    assert await repository.get_by_id(uuid4()) is None


# -------------------------
# get_filtered
# -------------------------


async def test_get_filtered_without_filters_returns_everything(repository):
    for _ in range(3):
        await repository.create(make_event())

    result = await repository.get_filtered(pagination=Pagination())

    assert result.total == 3
    assert len(result.items) == 3


async def test_get_filtered_by_type_and_user(repository):
    match = await repository.create(make_event())
    await repository.create(make_event(user="other"))
    await repository.create(make_event(type=EventType.LOGIN_SUCCESS))

    result = await repository.get_filtered(
        pagination=Pagination(),
        event_type=EventType.LOGIN_FAILED,
        user="astriddominguez",
    )

    assert result.total == 1
    assert result.items == [match]


async def test_get_filtered_by_date_range_includes_the_limits(repository):
    start, end = NOW - timedelta(days=1), NOW
    await repository.create(make_event(timestamp=start - timedelta(seconds=1)))
    on_start = await repository.create(make_event(timestamp=start))
    on_end = await repository.create(make_event(timestamp=end))
    await repository.create(make_event(timestamp=end + timedelta(seconds=1)))

    result = await repository.get_filtered(
        pagination=Pagination(sort_order=SortOrder.ASC),
        start_date=start,
        end_date=end,
    )

    assert result.total == 2
    assert result.items == [on_start, on_end]


async def test_get_filtered_with_no_matches_returns_an_empty_list(repository):
    await repository.create(make_event())

    result = await repository.get_filtered(pagination=Pagination(), user="nobody")

    assert result.total == 0
    assert result.items == []


async def test_get_filtered_paginates_and_sorts(repository):
    # Events at NOW, NOW-1h, ..., NOW-4h, inserted in random order on purpose.
    for hours in (2, 0, 4, 1, 3):
        await repository.create(make_event(timestamp=NOW - timedelta(hours=hours)))

    page = await repository.get_filtered(
        pagination=Pagination(page=2, per_page=2, sort_order=SortOrder.DESC)
    )

    # total counts every match, not only the page.
    assert page.total == 5
    assert [e.timestamp for e in page.items] == [
        NOW - timedelta(hours=2),
        NOW - timedelta(hours=3),
    ]
