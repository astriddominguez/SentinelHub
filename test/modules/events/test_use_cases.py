from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import AsyncMock

import pytest

from app.modules.events.application.exceptions import EventInvalidDateRangeException
from app.modules.events.application.use_cases import CreateEvent, ListEvents
from app.modules.events.domain.entities import Event, EventList
from app.modules.events.domain.enums import EventType
from app.modules.shared.domain.entities import Pagination

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def repository():
    return AsyncMock()


@pytest.fixture
def event():
    return Event(type=EventType.LOGIN_FAILED, user="astriddominguez")


async def test_create_event_return_event(repository, event):
    repository.create.return_value = event

    ce = CreateEvent(repository)
    result = await ce.execute(event)

    repository.create.assert_awaited_once_with(event)
    assert result == event


async def test_list_events_passes_filters_to_repository(repository, event):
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

    result = await ListEvents(repository).execute(**filters)

    repository.get_filtered.assert_awaited_once_with(**filters)
    assert result is expected


async def test_list_events_rejects_start_after_end(repository):
    now = datetime.now(UTC)

    with pytest.raises(EventInvalidDateRangeException):
        await ListEvents(repository).execute(
            pagination=Pagination(),
            start_date=now,
            end_date=now - timedelta(days=1),
        )

    # Si las fechas son inválidas, nunca debe llegar al repositorio
    repository.get_filtered.assert_not_awaited()
