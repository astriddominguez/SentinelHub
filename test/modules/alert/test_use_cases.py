from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from typing import Any
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest

from app.modules.alert.application.exceptions import (
    AlertAssigneeNotFoundException,
    AlertException,
    AlertIdNotFoundException,
    AlertInvalidAssigneeRoleException,
    AlertInvalidDateRangeException,
    AlertStateConflictException,
)
from app.modules.alert.application.use_cases import AlertUseCases, UpdateAlert
from app.modules.alert.domain.entities import Alert, AlertList
from app.modules.alert.domain.enums import AlertSeverity, AlertStatus
from app.modules.audit.domain.enums import AuditAction, AuditEntity
from app.modules.shared.domain.entities import Pagination
from app.modules.shared.domain.enums import ResponseMessages, Role, SortOrder
from app.modules.user.domain.entities import User
from test.modules.alert.fakes import InMemoryAlertRepository
from test.modules.audit.fakes import InMemoryAuditRepository
from test.modules.shared.fakes import InMemoryUnitOfWork
from test.modules.user.fakes import InMemoryUserRepository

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


# Commented out together with AlertUseCases.create, which is not used.
# async def test_create_returns_alert(use_cases, repository, alert):
#     repository.create.return_value = alert
#
#     result = await use_cases.create(alert)
#
#     repository.create.assert_awaited_once_with(alert)
#     assert result == alert
#
#
# async def test_create_unexpected_error_raises_alert_exception(
#     use_cases, repository, alert
# ):
#     repository.create.side_effect = RuntimeError("connection lost")
#
#     with pytest.raises(AlertException):
#         await use_cases.create(alert)
#
#
# async def test_create_domain_error_raises_domain_exception(
#     use_cases, repository, alert
# ):
#     repository.create.side_effect = DomainErrors(["Subject can't be empty."])
#
#     with pytest.raises(DomainException):
#         await use_cases.create(alert)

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


async def test_memory_get_by_id_returns_the_stored_alert(
    memory_use_cases, memory_repository, alert
):
    created = await memory_repository.create(alert)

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


# -------------------------
# UpdateAlert
# -------------------------


@pytest.fixture
def audit_repository() -> InMemoryAuditRepository:
    return InMemoryAuditRepository()


@pytest.fixture
def user_repository() -> InMemoryUserRepository:
    return InMemoryUserRepository()


@pytest.fixture
def unit_of_work() -> InMemoryUnitOfWork:
    return InMemoryUnitOfWork()


@pytest.fixture
def update_alert(
    memory_repository: InMemoryAlertRepository,
    audit_repository: InMemoryAuditRepository,
    user_repository: InMemoryUserRepository,
    unit_of_work: InMemoryUnitOfWork,
) -> UpdateAlert:
    return UpdateAlert(
        alert_repository=memory_repository,
        audit_repository=audit_repository,
        user_repository=user_repository,
        unit_of_work=unit_of_work,
    )


async def test_update_changes_status(
    memory_repository, update_alert, audit_repository, unit_of_work
):
    alert = await memory_repository.create(
        Alert(rule="brute_force", severity=AlertSeverity.HIGH, subject="jdoe")
    )
    performed_by = uuid4()

    updated = await update_alert.update(
        alert.id, performed_by=performed_by, status=AlertStatus.IN_REVIEW
    )

    assert updated.id == alert.id
    assert updated.status == AlertStatus.IN_REVIEW
    # Saved, not only returned
    assert (await memory_repository.get_by_id(alert.id)).status == AlertStatus.IN_REVIEW
    # One audit log entry, with the value before and after
    assert len(audit_repository.audit_logs) == 1
    audit = audit_repository.audit_logs[0]
    assert audit.user_id == performed_by
    assert audit.action == AuditAction.ALERT_STATUS_CHANGED
    assert audit.entity == AuditEntity.ALERT
    assert audit.entity_id == str(alert.id)
    assert audit.old_value == {"status": "new"}
    assert audit.new_value == {"status": "in_review"}
    # Everything saved together, once
    assert unit_of_work.commits == 1
    assert unit_of_work.rollbacks == 0


async def test_update_assigns_analyst(
    memory_repository, update_alert, audit_repository, user_repository, unit_of_work
):
    alert = await memory_repository.create(
        Alert(rule="brute_force", severity=AlertSeverity.HIGH, subject="jdoe")
    )

    analyst = await user_repository.create(
        User(email="jdoe@example.com", role=Role.ANALYST)
    )
    performed_by = uuid4()
    updated = await update_alert.update(
        alert.id, performed_by=performed_by, assigned_to=analyst.id
    )

    assert updated.id == alert.id
    assert updated.assigned_to == analyst.id
    # Saved, not only returned
    assert (await memory_repository.get_by_id(alert.id)).assigned_to == analyst.id
    # One audit log entry, with the value before and after
    assert len(audit_repository.audit_logs) == 1
    audit = audit_repository.audit_logs[0]
    assert audit.user_id == performed_by
    assert audit.action == AuditAction.ALERT_ASSIGNED
    assert audit.entity == AuditEntity.ALERT
    assert audit.entity_id == str(alert.id)
    assert audit.old_value == {"assigned_to": None}
    assert audit.new_value == {"assigned_to": str(analyst.id)}
    # Everything saved together, once
    assert unit_of_work.commits == 1
    assert unit_of_work.rollbacks == 0


async def test_update_unknown_alert_raises_not_found(
    audit_repository, update_alert, unit_of_work
):
    fake_alert_id = uuid4()

    with pytest.raises(AlertIdNotFoundException) as exc_info:
        await update_alert.update(
            fake_alert_id, performed_by=uuid4(), assigned_to=uuid4()
        )

    exception = exc_info.value

    assert exception.status_code == HTTPStatus.NOT_FOUND
    assert exception.message == ResponseMessages.RESOURCE_NOT_FOUND.value
    assert exception.data == {
        "errors": f"Alert with identifier '{fake_alert_id}' not found."
    }

    # Nothing is left half done: no commit, a rollback, no audit log
    assert unit_of_work.commits == 0
    assert unit_of_work.rollbacks == 1
    assert audit_repository.audit_logs == []


async def test_update_with_unknown_assignee_raises_422(
    memory_repository, update_alert, audit_repository, unit_of_work
):
    alert = await memory_repository.create(
        Alert(rule="brute_force", severity=AlertSeverity.HIGH, subject="jdoe")
    )

    fake_analyst_id = uuid4()
    with pytest.raises(AlertAssigneeNotFoundException) as exc_info:
        await update_alert.update(
            alert.id, performed_by=uuid4(), assigned_to=fake_analyst_id
        )

    exception = exc_info.value

    assert exception.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert exception.message == ResponseMessages.VALIDATION_ERROR.value
    assert exception.data == {
        "errors": [f"User with identifier '{fake_analyst_id}' not found."]
    }

    # Nothing is left half done: no commit, a rollback, no audit log
    assert unit_of_work.commits == 0
    assert unit_of_work.rollbacks == 1
    assert audit_repository.audit_logs == []
    # The alert in the repository is not assigned
    assert (await memory_repository.get_by_id(alert.id)).assigned_to is None


async def test_update_with_viewer_assignee_raises_422(
    memory_repository, update_alert, audit_repository, user_repository, unit_of_work
):
    alert = await memory_repository.create(
        Alert(rule="brute_force", severity=AlertSeverity.HIGH, subject="jdoe")
    )
    viewer = await user_repository.create(
        User(email="viewer@example.com", role=Role.VIEWER)
    )

    with pytest.raises(AlertInvalidAssigneeRoleException) as exc_info:
        await update_alert.update(alert.id, performed_by=uuid4(), assigned_to=viewer.id)

    assert exc_info.value.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert unit_of_work.commits == 0
    assert unit_of_work.rollbacks == 1
    assert audit_repository.audit_logs == []
    assert (await memory_repository.get_by_id(alert.id)).assigned_to is None


async def test_update_assigns_admin(memory_repository, update_alert, user_repository):
    # Decision: analysts and admins can be assigned, viewers can't
    alert = await memory_repository.create(
        Alert(rule="brute_force", severity=AlertSeverity.HIGH, subject="jdoe")
    )
    admin = await user_repository.create(
        User(email="admin@example.com", role=Role.ADMIN)
    )

    updated = await update_alert.update(
        alert.id, performed_by=uuid4(), assigned_to=admin.id
    )

    assert updated.assigned_to == admin.id


async def test_update_status_and_analyst_together(
    memory_repository, update_alert, audit_repository, user_repository, unit_of_work
):
    alert = await memory_repository.create(
        Alert(rule="brute_force", severity=AlertSeverity.HIGH, subject="jdoe")
    )
    analyst = await user_repository.create(
        User(email="ana@example.com", role=Role.ANALYST)
    )

    updated = await update_alert.update(
        alert.id,
        performed_by=uuid4(),
        status=AlertStatus.IN_REVIEW,
        assigned_to=analyst.id,
    )

    assert updated.status == AlertStatus.IN_REVIEW
    assert updated.assigned_to == analyst.id
    # One audit log entry per change, saved in the same commit
    assert [audit.action for audit in audit_repository.audit_logs] == [
        AuditAction.ALERT_ASSIGNED,
        AuditAction.ALERT_STATUS_CHANGED,
    ]
    assert unit_of_work.commits == 1


async def test_update_invalid_transition_raises_409(
    memory_repository, update_alert, audit_repository, unit_of_work
):
    alert = await memory_repository.create(
        Alert(
            rule="brute_force",
            severity=AlertSeverity.HIGH,
            subject="jdoe",
            status=AlertStatus.RESOLVED,
        )
    )

    with pytest.raises(AlertStateConflictException) as exc_info:
        await update_alert.update(
            alert.id, performed_by=uuid4(), status=AlertStatus.NEW
        )

    exception = exc_info.value
    assert exception.status_code == HTTPStatus.CONFLICT
    assert exception.message == ResponseMessages.STATE_CONFLICT.value
    assert exception.data == {
        "errors": ["Alert status can't change from 'resolved' to 'new'."]
    }
    assert unit_of_work.commits == 0
    assert unit_of_work.rollbacks == 1
    assert audit_repository.audit_logs == []
    assert (await memory_repository.get_by_id(alert.id)).status == AlertStatus.RESOLVED


async def test_update_assigning_a_closed_alert_raises_409(
    memory_repository, update_alert, audit_repository, user_repository, unit_of_work
):
    alert = await memory_repository.create(
        Alert(
            rule="brute_force",
            severity=AlertSeverity.HIGH,
            subject="jdoe",
            status=AlertStatus.FALSE_POSITIVE,
        )
    )
    analyst = await user_repository.create(
        User(email="ana@example.com", role=Role.ANALYST)
    )

    with pytest.raises(AlertStateConflictException) as exc_info:
        await update_alert.update(
            alert.id, performed_by=uuid4(), assigned_to=analyst.id
        )

    assert exc_info.value.status_code == HTTPStatus.CONFLICT
    assert unit_of_work.commits == 0
    assert unit_of_work.rollbacks == 1
    assert audit_repository.audit_logs == []


async def test_update_valid_assignment_with_invalid_status_saves_nothing(
    memory_repository, update_alert, audit_repository, user_repository, unit_of_work
):
    # The assignment is valid but the status change is not: nothing is saved,
    # not even the part that was valid.
    alert = await memory_repository.create(
        Alert(rule="brute_force", severity=AlertSeverity.HIGH, subject="jdoe")
    )
    analyst = await user_repository.create(
        User(email="ana@example.com", role=Role.ANALYST)
    )

    with pytest.raises(AlertStateConflictException):
        await update_alert.update(
            alert.id,
            performed_by=uuid4(),
            status=AlertStatus.RESOLVED,  # new → resolved is not allowed
            assigned_to=analyst.id,
        )

    saved = await memory_repository.get_by_id(alert.id)
    assert saved.assigned_to is None
    assert saved.status == AlertStatus.NEW
    assert audit_repository.audit_logs == []
    assert unit_of_work.commits == 0
    assert unit_of_work.rollbacks == 1


async def test_update_rolls_back_when_the_audit_log_fails(
    memory_repository, update_alert, audit_repository, unit_of_work
):
    # RETO: the change and its audit log entry are saved together. If saving
    # the audit log fails, the use case must not commit the alert change.
    alert = await memory_repository.create(
        Alert(rule="brute_force", severity=AlertSeverity.HIGH, subject="jdoe")
    )
    audit_repository.create = AsyncMock(side_effect=RuntimeError("database down"))

    with pytest.raises(AlertException):
        await update_alert.update(
            alert.id, performed_by=uuid4(), status=AlertStatus.IN_REVIEW
        )

    assert unit_of_work.commits == 0
    assert unit_of_work.rollbacks == 1
