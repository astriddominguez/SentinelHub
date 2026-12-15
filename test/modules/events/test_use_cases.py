from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from typing import Any
from unittest.mock import AsyncMock
from uuid import UUID

import pytest

from app.modules.events.application.exceptions import (
    EventException,
    EventIdNotFoundException,
    EventInvalidDateRangeException,
)
from app.modules.events.application.use_cases import EventUseCases
from app.modules.events.domain.entities import Event, EventList
from app.modules.events.domain.enums import EventType
from app.modules.shared.application.exceptions import DomainException
from app.modules.shared.domain.entities import DomainErrors, Pagination
from app.modules.shared.domain.enums import SortOrder
from test.modules.events.fakes import InMemoryEventRepository

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def repository():
    return AsyncMock()


@pytest.fixture
def memory_repository():
    return InMemoryEventRepository()


@pytest.fixture
def memory_use_cases(memory_repository):
    return EventUseCases(memory_repository)


@pytest.fixture
def use_cases(repository):
    return EventUseCases(repository)


@pytest.fixture
def event():
    return Event(type=EventType.LOGIN_FAILED, user="astriddominguez")


# -------------------------
# create
# -------------------------


async def test_create_returns_event(use_cases, repository, event):
    repository.create.return_value = event

    result = await use_cases.create(event)

    repository.create.assert_awaited_once_with(event)
    assert result == event


async def test_create_unexpected_error_raises_event_exception(
    use_cases, repository, event
):
    repository.create.side_effect = RuntimeError("connection lost")

    with pytest.raises(EventException):
        await use_cases.create(event)


async def test_create_domain_error_raises_domain_exception(
    use_cases, repository, event
):
    repository.create.side_effect = DomainErrors(["User can't be empty"])

    with pytest.raises(DomainException):
        await use_cases.create(event)


# -------------------------
# get_by_id
# -------------------------


async def test_get_by_id_returns_event(use_cases, repository, event):
    repository.get_by_id.return_value = event

    result = await use_cases.get_by_id(event.id)

    repository.get_by_id.assert_awaited_once_with(event.id)
    assert result is event


async def test_get_by_id_not_found_raises_404(use_cases, repository, event):
    repository.get_by_id.return_value = None

    with pytest.raises(EventIdNotFoundException) as exc_info:
        await use_cases.get_by_id(event.id)

    assert exc_info.value.status_code == HTTPStatus.NOT_FOUND
    assert str(event.id) in exc_info.value.data["errors"]


async def test_get_by_id_unexpected_error_raises_event_exception(
    use_cases, repository, event
):
    repository.get_by_id.side_effect = RuntimeError("connection lost")

    with pytest.raises(EventException):
        await use_cases.get_by_id(event.id)


# -------------------------
# get_all
# -------------------------


async def test_get_all_passes_filters_to_repository(use_cases, repository, event):
    now = datetime.now(UTC)
    filters: dict[str, Any] = {
        "pagination": Pagination(),
        "event_type": EventType.LOGIN_FAILED,
        "user": "astriddominguez",
        "start_date": now - timedelta(days=1),
        "end_date": now,
    }
    expected = EventList(items=[event], total=1)
    repository.get_filtered.return_value = expected

    result = await use_cases.get_all(**filters)

    repository.get_filtered.assert_awaited_once_with(**filters)
    assert result is expected


async def test_get_all_without_filters_passes_none(use_cases, repository):
    repository.get_filtered.return_value = EventList(items=[], total=0)
    pagination = Pagination()

    await use_cases.get_all(pagination=pagination)

    repository.get_filtered.assert_awaited_once_with(
        pagination=pagination,
        event_type=None,
        user=None,
        start_date=None,
        end_date=None,
    )


async def test_get_all_accepts_equal_start_and_end(use_cases, repository):
    now = datetime.now(UTC)
    repository.get_filtered.return_value = EventList(items=[], total=0)

    await use_cases.get_all(pagination=Pagination(), start_date=now, end_date=now)

    repository.get_filtered.assert_awaited_once()


async def test_get_all_rejects_start_after_end(use_cases, repository):
    now = datetime.now(UTC)

    with pytest.raises(EventInvalidDateRangeException):
        await use_cases.get_all(
            pagination=Pagination(),
            start_date=now,
            end_date=now - timedelta(days=1),
        )

    # Si las fechas son inválidas, nunca debe llegar al repositorio
    repository.get_filtered.assert_not_awaited()


async def test_get_all_unexpected_error_raises_event_exception(use_cases, repository):
    repository.get_filtered.side_effect = RuntimeError("connection lost")

    with pytest.raises(EventException):
        await use_cases.get_all(pagination=Pagination())


# -------------------------
# With the in-memory repository: store real events and check the results
# -------------------------

BASE = datetime(2026, 12, 1, tzinfo=UTC)


def make_event(hour: int, **fields: Any) -> Event:
    # Fixed timestamps (BASE + hour) so sorting and date filters are deterministic.
    values: dict[str, Any] = {"type": EventType.LOGIN_FAILED, "user": "jdoe", **fields}
    return Event(timestamp=BASE + timedelta(hours=hour), **values)


async def create_all(use_cases: EventUseCases, events: list[Event]) -> None:
    for event in events:
        await use_cases.create(event)


async def test_memory_create_then_get_by_id_returns_the_event(memory_use_cases, event):
    await memory_use_cases.create(event)

    result = await memory_use_cases.get_by_id(event.id)

    assert result == event


async def test_memory_get_by_id_missing_raises_not_found(memory_use_cases, event):
    await memory_use_cases.create(event)

    with pytest.raises(EventIdNotFoundException):
        await memory_use_cases.get_by_id(make_event(0).id)


async def test_memory_get_all_paginates(memory_use_cases):
    await create_all(memory_use_cases, [make_event(hour) for hour in range(25)])

    first = await memory_use_cases.get_all(pagination=Pagination(page=1, per_page=10))
    last = await memory_use_cases.get_all(pagination=Pagination(page=3, per_page=10))

    assert first.total == last.total == 25
    assert len(first.items) == 10
    assert len(last.items) == 5


async def test_memory_get_all_pages_do_not_overlap(memory_use_cases):
    await create_all(memory_use_cases, [make_event(hour) for hour in range(25)])

    ids: set[UUID] = set()
    for page in (1, 2, 3):
        result = await memory_use_cases.get_all(
            pagination=Pagination(page=page, per_page=10)
        )
        ids.update(event.id for event in result.items)

    assert len(ids) == 25


async def test_memory_get_all_filters_by_user(memory_use_cases):
    await create_all(
        memory_use_cases,
        [
            make_event(0, user="jdoe"),
            make_event(1, user="ana"),
            make_event(2, user="jdoe"),
        ],
    )

    result = await memory_use_cases.get_all(pagination=Pagination(), user="jdoe")

    assert result.total == 2
    assert {event.user for event in result.items} == {"jdoe"}


async def test_memory_get_all_filters_by_type(memory_use_cases):
    await create_all(
        memory_use_cases,
        [
            make_event(0, type=EventType.LOGIN_FAILED),
            make_event(1, type=EventType.FILE_ACCESS),
            make_event(2, type=EventType.LOGIN_FAILED),
        ],
    )

    result = await memory_use_cases.get_all(
        pagination=Pagination(), event_type=EventType.FILE_ACCESS
    )

    assert result.total == 1
    assert result.items[0].type is EventType.FILE_ACCESS


async def test_memory_get_all_date_range_is_inclusive(memory_use_cases):
    await create_all(memory_use_cases, [make_event(hour) for hour in range(6)])

    result = await memory_use_cases.get_all(
        pagination=Pagination(),
        start_date=BASE + timedelta(hours=2),
        end_date=BASE + timedelta(hours=4),
    )

    # Hours 2, 3 and 4: both limits are included.
    assert sorted(event.timestamp.hour for event in result.items) == [2, 3, 4]


async def test_memory_get_all_combines_filters(memory_use_cases):
    await create_all(
        memory_use_cases,
        [
            make_event(0, user="jdoe", type=EventType.LOGIN_FAILED),
            make_event(1, user="jdoe", type=EventType.FILE_ACCESS),
            make_event(2, user="ana", type=EventType.LOGIN_FAILED),
            make_event(9, user="jdoe", type=EventType.LOGIN_FAILED),
        ],
    )

    result = await memory_use_cases.get_all(
        pagination=Pagination(),
        user="jdoe",
        event_type=EventType.LOGIN_FAILED,
        end_date=BASE + timedelta(hours=5),
    )

    assert [event.timestamp.hour for event in result.items] == [0]


@pytest.mark.parametrize(
    ("sort_order", "expected_hours"),
    [(SortOrder.DESC, [2, 1, 0]), (SortOrder.ASC, [0, 1, 2])],
)
async def test_memory_get_all_sorts_by_timestamp(
    memory_use_cases, sort_order, expected_hours
):
    # Created out of order, so the result order comes from sorting.
    await create_all(memory_use_cases, [make_event(1), make_event(2), make_event(0)])

    result = await memory_use_cases.get_all(
        pagination=Pagination(sort_order=sort_order)
    )

    assert [event.timestamp.hour for event in result.items] == expected_hours


async def test_memory_get_all_empty_repository(memory_use_cases):
    result = await memory_use_cases.get_all(pagination=Pagination())

    assert result.total == 0
    assert result.items == []
