from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from typing import Any
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest

from app.modules.alert.application.exceptions import (
    AlertException,
    AlertIdNotFoundException,
    AlertInvalidDateRangeException,
)
from app.modules.alert.application.use_cases import AlertUseCases
from app.modules.alert.domain.entities import Alert, AlertList
from app.modules.alert.domain.enums import AlertSeverity, AlertStatus
from app.modules.shared.application.exceptions import DomainException
from app.modules.shared.domain.entities import DomainErrors, Pagination
from app.modules.shared.domain.enums import SortOrder
from test.modules.alert.fakes import InMemoryAlertRepository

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
def use_cases(repository: AsyncMock) -> AlertUseCases:
    return AlertUseCases(repository)


@pytest.fixture
def memory_repository() -> InMemoryAlertRepository:
    return InMemoryAlertRepository()


@pytest.fixture
def memory_use_cases(memory_repository: InMemoryAlertRepository) -> AlertUseCases:
    return AlertUseCases(memory_repository)


@pytest.fixture
def alert() -> Alert:
    now = datetime.now(UTC)
    return Alert(
        id=uuid4(),
        rule="brute_force",
        severity=AlertSeverity.HIGH,
        status=AlertStatus.NEW,
        subject="jdoe",
        event_ids=[uuid4()],
        created_at=now,
        updated_at=now,
    )


# -------------------------
# create
# -------------------------


async def test_create_returns_alert(use_cases, repository, alert):
    repository.create.return_value = alert

    result = await use_cases.create(alert)

    repository.create.assert_awaited_once_with(alert)
    assert result == alert


async def test_create_unexpected_error_raises_alert_exception(
    use_cases, repository, alert
):
    repository.create.side_effect = RuntimeError("connection lost")

    with pytest.raises(AlertException):
        await use_cases.create(alert)


async def test_create_domain_error_raises_domain_exception(
    use_cases, repository, alert
):
    repository.create.side_effect = DomainErrors(["Subject can't be empty."])

    with pytest.raises(DomainException):
        await use_cases.create(alert)


# -------------------------
# get_by_id
# -------------------------


async def test_get_by_id_returns_alert(use_cases, repository, alert):
    repository.get_by_id.return_value = alert

    result = await use_cases.get_by_id(alert.id)

    repository.get_by_id.assert_awaited_once_with(alert.id)
    assert result is alert


async def test_get_by_id_not_found_raises_404(use_cases, repository, alert):
    repository.get_by_id.return_value = None

    with pytest.raises(AlertIdNotFoundException) as exc_info:
        await use_cases.get_by_id(alert.id)

    assert exc_info.value.status_code == HTTPStatus.NOT_FOUND
    assert str(alert.id) in exc_info.value.data["errors"]


async def test_get_by_id_unexpected_error_raises_alert_exception(
    use_cases, repository, alert
):
    repository.get_by_id.side_effect = RuntimeError("connection lost")

    with pytest.raises(AlertException):
        await use_cases.get_by_id(alert.id)


# -------------------------
# get_all
# -------------------------


async def test_get_all_passes_filters_to_repository(use_cases, repository, alert):
    now = datetime.now(UTC)
    filters: dict[str, Any] = {
        "pagination": Pagination(),
        "status": AlertStatus.IN_REVIEW,
        "severity": AlertSeverity.CRITICAL,
        "assigned_to": uuid4(),
        "start_date": now - timedelta(days=1),
        "end_date": now,
    }
    expected = AlertList(items=[alert], total=1)
    repository.get_filtered.return_value = expected

    result = await use_cases.get_all(**filters)

    repository.get_filtered.assert_awaited_once_with(**filters)
    assert result is expected


async def test_get_all_without_filters_passes_none(use_cases, repository):
    repository.get_filtered.return_value = AlertList(items=[], total=0)
    pagination = Pagination()

    await use_cases.get_all(pagination=pagination)

    repository.get_filtered.assert_awaited_once_with(
        pagination=pagination,
        status=None,
        severity=None,
        assigned_to=None,
        start_date=None,
        end_date=None,
    )


async def test_get_all_accepts_equal_start_and_end(use_cases, repository):
    now = datetime.now(UTC)
    repository.get_filtered.return_value = AlertList(items=[], total=0)

    await use_cases.get_all(pagination=Pagination(), start_date=now, end_date=now)

    repository.get_filtered.assert_awaited_once()


async def test_get_all_rejects_start_after_end(use_cases, repository):
    now = datetime.now(UTC)
    pagination = Pagination()
    yesterday = now - timedelta(days=1)

    with pytest.raises(AlertInvalidDateRangeException) as exc_info:
        await use_cases.get_all(
            pagination=pagination, start_date=now, end_date=yesterday
        )

    assert exc_info.value.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    # With an invalid range the repository is never called
    repository.get_filtered.assert_not_awaited()


async def test_get_all_unexpected_error_raises_alert_exception(use_cases, repository):
    repository.get_filtered.side_effect = RuntimeError("connection lost")

    with pytest.raises(AlertException):
        await use_cases.get_all(pagination=Pagination())


# -------------------------
# With the in-memory repository: store real alerts and check the results
# -------------------------

BASE = datetime(2026, 12, 1, tzinfo=UTC)


def store(repository: InMemoryAlertRepository, hour: int, **fields: Any) -> Alert:
    # Stored directly, not through create(): create() sets created_at to now,
    # and these tests need fixed dates (BASE + hour) to be deterministic.
    created_at = BASE + timedelta(hours=hour)
    values: dict[str, Any] = {
        "rule": "brute_force",
        "severity": AlertSeverity.HIGH,
        "subject": "jdoe",
        **fields,
    }
    alert = Alert(id=uuid4(), created_at=created_at, updated_at=created_at, **values)
    repository.alerts[alert.id] = alert
    return alert


async def test_memory_create_then_get_by_id_returns_the_alert(memory_use_cases, alert):
    created = await memory_use_cases.create(alert)

    result = await memory_use_cases.get_by_id(created.id)

    assert result == created


async def test_memory_get_by_id_missing_raises_not_found(
    memory_use_cases, memory_repository
):
    store(memory_repository, 0)

    with pytest.raises(AlertIdNotFoundException):
        await memory_use_cases.get_by_id(uuid4())


async def test_memory_get_by_id_inactive_raises_not_found(
    memory_use_cases, memory_repository
):
    alert = store(memory_repository, 0)
    alert.deactivate()

    with pytest.raises(AlertIdNotFoundException):
        await memory_use_cases.get_by_id(alert.id)


async def test_memory_get_all_paginates(memory_use_cases, memory_repository):
    for hour in range(25):
        store(memory_repository, hour)

    first = await memory_use_cases.get_all(pagination=Pagination(page=1, per_page=10))
    last = await memory_use_cases.get_all(pagination=Pagination(page=3, per_page=10))

    assert first.total == last.total == 25
    assert len(first.items) == 10
    assert len(last.items) == 5


async def test_memory_get_all_pages_do_not_overlap(memory_use_cases, memory_repository):
    for hour in range(25):
        store(memory_repository, hour)

    ids: set[UUID] = set()
    for page in (1, 2, 3):
        result = await memory_use_cases.get_all(
            pagination=Pagination(page=page, per_page=10)
        )
        ids.update(alert.id for alert in result.items)

    assert len(ids) == 25


async def test_memory_get_all_filters_by_status(memory_use_cases, memory_repository):
    store(memory_repository, 0, status=AlertStatus.NEW)
    store(memory_repository, 1, status=AlertStatus.RESOLVED)
    store(memory_repository, 2, status=AlertStatus.NEW)

    result = await memory_use_cases.get_all(
        pagination=Pagination(), status=AlertStatus.NEW
    )

    assert result.total == 2
    assert {alert.status for alert in result.items} == {AlertStatus.NEW}


async def test_memory_get_all_filters_by_severity(memory_use_cases, memory_repository):
    store(memory_repository, 0, severity=AlertSeverity.HIGH)
    store(memory_repository, 1, severity=AlertSeverity.CRITICAL)

    result = await memory_use_cases.get_all(
        pagination=Pagination(), severity=AlertSeverity.CRITICAL
    )

    assert result.total == 1
    assert result.items[0].severity is AlertSeverity.CRITICAL


async def test_memory_get_all_filters_by_assigned_to(
    memory_use_cases, memory_repository
):
    analyst_id = uuid4()
    expected = store(memory_repository, 0, assigned_to=analyst_id)
    store(memory_repository, 1, assigned_to=uuid4())
    store(memory_repository, 2)  # not assigned

    result = await memory_use_cases.get_all(
        pagination=Pagination(), assigned_to=analyst_id
    )

    assert [alert.id for alert in result.items] == [expected.id]


async def test_memory_get_all_date_range_is_inclusive(
    memory_use_cases, memory_repository
):
    for hour in range(6):
        store(memory_repository, hour)

    result = await memory_use_cases.get_all(
        pagination=Pagination(),
        start_date=BASE + timedelta(hours=2),
        end_date=BASE + timedelta(hours=4),
    )

    # Hours 2, 3 and 4: both limits are included.
    assert sorted(alert.created_at.hour for alert in result.items) == [2, 3, 4]


async def test_memory_get_all_combines_filters(memory_use_cases, memory_repository):
    store(memory_repository, 0, status=AlertStatus.NEW, severity=AlertSeverity.HIGH)
    store(memory_repository, 1, status=AlertStatus.NEW, severity=AlertSeverity.LOW)
    store(
        memory_repository, 2, status=AlertStatus.RESOLVED, severity=AlertSeverity.HIGH
    )
    store(memory_repository, 9, status=AlertStatus.NEW, severity=AlertSeverity.HIGH)

    result = await memory_use_cases.get_all(
        pagination=Pagination(),
        status=AlertStatus.NEW,
        severity=AlertSeverity.HIGH,
        end_date=BASE + timedelta(hours=5),
    )

    assert [alert.created_at.hour for alert in result.items] == [0]


@pytest.mark.parametrize(
    ("sort_order", "expected_hours"),
    [(SortOrder.DESC, [2, 1, 0]), (SortOrder.ASC, [0, 1, 2])],
)
async def test_memory_get_all_sorts_by_created_at(
    memory_use_cases, memory_repository, sort_order, expected_hours
):
    # Stored out of order, so the result order comes from sorting.
    for hour in (1, 2, 0):
        store(memory_repository, hour)

    result = await memory_use_cases.get_all(
        pagination=Pagination(sort_order=sort_order)
    )

    assert [alert.created_at.hour for alert in result.items] == expected_hours


async def test_memory_get_all_ignores_inactive_alerts(
    memory_use_cases, memory_repository
):
    active = store(memory_repository, 0)
    store(memory_repository, 1).deactivate()

    result = await memory_use_cases.get_all(pagination=Pagination())

    assert [alert.id for alert in result.items] == [active.id]


async def test_memory_get_all_empty_repository(memory_use_cases):
    result = await memory_use_cases.get_all(pagination=Pagination())

    assert result.total == 0
    assert result.items == []
