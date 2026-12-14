from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from typing import Any
from unittest.mock import AsyncMock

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

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def repository():
    return AsyncMock()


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
