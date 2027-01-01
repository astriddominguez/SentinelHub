from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from typing import Any
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.modules.audit.application.exceptions import (
    AuditException,
    AuditInvalidDateRangeException,
)
from app.modules.audit.application.use_cases import AuditUseCases
from app.modules.audit.domain.entities import AuditLog, AuditLogList
from app.modules.audit.domain.enums import AuditAction, AuditEntity
from app.modules.shared.domain.entities import Pagination
from test.modules.audit.fakes import InMemoryAuditRepository

pytestmark = pytest.mark.anyio

# -------------------------
# Fixtures
# -------------------------


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def repository() -> AsyncMock:
    return AsyncMock()


@pytest.fixture
def use_cases(repository: AsyncMock) -> AuditUseCases:
    return AuditUseCases(repository=repository)


@pytest.fixture
def memory_repository() -> InMemoryAuditRepository:
    return InMemoryAuditRepository()


@pytest.fixture
def memory_use_cases(memory_repository: InMemoryAuditRepository) -> AuditUseCases:
    return AuditUseCases(repository=memory_repository)


def make_audit_log(**overrides: Any) -> AuditLog:
    values: dict[str, Any] = {
        "user_id": uuid4(),
        "action": AuditAction.ALERT_STATUS_CHANGED,
        "entity": AuditEntity.ALERT,
        "entity_id": str(uuid4()),
        "old_value": {"status": "new"},
        "new_value": {"status": "in_review"},
    }
    values.update(overrides)
    return AuditLog(**values)


# -------------------------
# get_all
# -------------------------


async def test_get_all_passes_filters_to_repository(use_cases, repository):
    now = datetime.now(UTC)
    filters = {
        "pagination": Pagination(),
        "user_id": uuid4(),
        "action": AuditAction.ALERT_ASSIGNED,
        "entity": AuditEntity.ALERT,
        "entity_id": str(uuid4()),
        "start_date": now - timedelta(days=1),
        "end_date": now,
    }
    expected = AuditLogList(items=[], total=0)
    repository.get_filtered.return_value = expected

    result = await use_cases.get_all(**filters)

    repository.get_filtered.assert_awaited_once_with(**filters)
    assert result is expected


async def test_get_all_without_filters_passes_none(use_cases, repository):
    repository.get_filtered.return_value = AuditLogList(items=[], total=0)
    pagination = Pagination()

    await use_cases.get_all(pagination=pagination)

    repository.get_filtered.assert_awaited_once_with(
        pagination=pagination,
        user_id=None,
        action=None,
        entity=None,
        entity_id=None,
        start_date=None,
        end_date=None,
    )


async def test_get_all_accepts_equal_start_and_end(use_cases, repository):
    now = datetime.now(UTC)
    repository.get_filtered.return_value = AuditLogList(items=[], total=0)

    await use_cases.get_all(pagination=Pagination(), start_date=now, end_date=now)

    repository.get_filtered.assert_awaited_once()


async def test_get_all_rejects_start_after_end(use_cases, repository):
    now = datetime.now(UTC)

    with pytest.raises(AuditInvalidDateRangeException) as exc_info:
        await use_cases.get_all(
            pagination=Pagination(), start_date=now, end_date=now - timedelta(days=1)
        )

    assert exc_info.value.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    # The repository is never asked: the dates are checked first.
    repository.get_filtered.assert_not_awaited()


async def test_get_all_unexpected_error_raises_audit_exception(use_cases, repository):
    repository.get_filtered.side_effect = RuntimeError("database down")

    with pytest.raises(AuditException) as exc_info:
        await use_cases.get_all(pagination=Pagination())

    assert exc_info.value.status_code == HTTPStatus.INTERNAL_SERVER_ERROR


async def test_get_all_filters_entries_with_memory_repository(
    memory_use_cases, memory_repository
):
    # End to end without a database: the use case and the fake together.
    assigned = await memory_repository.create(
        make_audit_log(action=AuditAction.ALERT_ASSIGNED)
    )
    await memory_repository.create(make_audit_log())

    result = await memory_use_cases.get_all(
        pagination=Pagination(), action=AuditAction.ALERT_ASSIGNED
    )

    assert result.total == 1
    assert [entry.id for entry in result.items] == [assigned.id]
