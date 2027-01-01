from http import HTTPStatus
from typing import Any
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.modules.alert.domain.entities import Alert
from app.modules.alert.domain.enums import AlertSeverity
from app.modules.audit.domain.enums import AuditAction, AuditEntity
from app.modules.incident.application.exceptions import (
    IncidentAlertConflictException,
    IncidentAlertNotFoundException,
    IncidentException,
    IncidentIdNotFoundException,
)
from app.modules.incident.application.use_cases import (
    CreateIncident,
    IncidentUseCases,
)
from app.modules.incident.domain.entities import Incident
from app.modules.incident.domain.enums import IncidentStatus
from app.modules.shared.application.exceptions import DomainException
from app.modules.shared.domain.entities import Pagination
from test.modules.alert.fakes import InMemoryAlertRepository
from test.modules.audit.fakes import InMemoryAuditRepository
from test.modules.incident.fakes import InMemoryIncidentRepository
from test.modules.shared.fakes import InMemoryUnitOfWork

pytestmark = pytest.mark.anyio

USER_ID = uuid4()

# -------------------------
# Fixtures
# -------------------------


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def incident_repository() -> InMemoryIncidentRepository:
    return InMemoryIncidentRepository()


@pytest.fixture
def alert_repository() -> InMemoryAlertRepository:
    return InMemoryAlertRepository()


@pytest.fixture
def audit_repository() -> InMemoryAuditRepository:
    return InMemoryAuditRepository()


@pytest.fixture
def unit_of_work() -> InMemoryUnitOfWork:
    return InMemoryUnitOfWork()


@pytest.fixture
def use_cases(incident_repository) -> IncidentUseCases:
    return IncidentUseCases(repository=incident_repository)


@pytest.fixture
def create_incident(
    incident_repository, alert_repository, audit_repository, unit_of_work
) -> CreateIncident:
    return CreateIncident(
        incident_repository=incident_repository,
        alert_repository=alert_repository,
        audit_repository=audit_repository,
        unit_of_work=unit_of_work,
    )


async def make_alert(
    alert_repository: InMemoryAlertRepository, **overrides: Any
) -> Alert:
    values: dict[str, Any] = {
        "rule": "brute_force",
        "severity": AlertSeverity.HIGH,
        "subject": "jdoe",
    }
    values.update(overrides)
    return await alert_repository.create(Alert(**values))


# -------------------------
# IncidentUseCases
# -------------------------


async def test_get_by_id_returns_incident(use_cases, incident_repository):
    created = await incident_repository.create(
        Incident(title="Brute force", created_by=USER_ID)
    )

    found = await use_cases.get_by_id(created.id)

    assert found == created


async def test_get_by_id_unknown_raises_404(use_cases):
    with pytest.raises(IncidentIdNotFoundException) as exc_info:
        await use_cases.get_by_id(uuid4())

    assert exc_info.value.status_code == HTTPStatus.NOT_FOUND


async def test_get_by_id_unexpected_error_raises_incident_exception():
    repository = AsyncMock()
    repository.get_by_id.side_effect = RuntimeError("database down")

    with pytest.raises(IncidentException):
        await IncidentUseCases(repository=repository).get_by_id(uuid4())


async def test_get_all_passes_filters_to_repository():
    repository = AsyncMock()
    pagination = Pagination()

    await IncidentUseCases(repository=repository).get_all(
        pagination=pagination, status=IncidentStatus.CLOSED
    )

    repository.get_filtered.assert_awaited_once_with(
        pagination=pagination, status=IncidentStatus.CLOSED
    )


async def test_get_all_unexpected_error_raises_incident_exception():
    repository = AsyncMock()
    repository.get_filtered.side_effect = RuntimeError("database down")

    with pytest.raises(IncidentException):
        await IncidentUseCases(repository=repository).get_all(pagination=Pagination())


# -------------------------
# CreateIncident
# -------------------------


async def test_create_without_alerts(
    create_incident, incident_repository, audit_repository, unit_of_work
):
    created = await create_incident.create(
        title="Brute force", description="Details", performed_by=USER_ID
    )

    assert created.id in incident_repository.incidents
    assert created.title == "Brute force"
    assert created.description == "Details"
    assert created.created_by == USER_ID
    assert created.status is IncidentStatus.OPEN
    assert unit_of_work.commits == 1
    # One entry: the incident was created
    [entry] = audit_repository.audit_logs
    assert entry.action is AuditAction.INCIDENT_CREATED
    assert entry.entity is AuditEntity.INCIDENT
    assert entry.entity_id == str(created.id)
    assert entry.user_id == USER_ID
    assert entry.old_value is None
    assert entry.new_value == {
        "title": "Brute force",
        "description": "Details",
        "alert_ids": [],
    }


async def test_create_groups_alerts(
    create_incident, alert_repository, audit_repository, unit_of_work
):
    first = await make_alert(alert_repository)
    second = await make_alert(alert_repository)

    created = await create_incident.create(
        title="Brute force", performed_by=USER_ID, alert_ids=[first.id, second.id]
    )

    for alert in (first, second):
        stored = await alert_repository.get_by_id(alert.id)
        assert stored.incident_id == created.id
    assert unit_of_work.commits == 1
    # incident.created + one alert.grouped per alert
    actions = [entry.action for entry in audit_repository.audit_logs]
    assert actions == [
        AuditAction.INCIDENT_CREATED,
        AuditAction.ALERT_GROUPED,
        AuditAction.ALERT_GROUPED,
    ]
    grouped = audit_repository.audit_logs[1]
    assert grouped.entity is AuditEntity.ALERT
    assert grouped.entity_id == str(first.id)
    assert grouped.old_value == {"incident_id": None}
    assert grouped.new_value == {"incident_id": str(created.id)}
    assert audit_repository.audit_logs[0].new_value["alert_ids"] == [
        str(first.id),
        str(second.id),
    ]


async def test_create_ignores_repeated_alert_ids(
    create_incident, alert_repository, audit_repository
):
    alert = await make_alert(alert_repository)

    await create_incident.create(
        title="Brute force", performed_by=USER_ID, alert_ids=[alert.id, alert.id]
    )

    # Grouped once, not a 409 against itself
    assert len(audit_repository.audit_logs) == 2


async def test_create_with_unknown_alert_raises_422_and_saves_nothing(
    create_incident,
    alert_repository,
    incident_repository,
    audit_repository,
    unit_of_work,
):
    alert = await make_alert(alert_repository)
    unknown = uuid4()

    with pytest.raises(IncidentAlertNotFoundException) as exc_info:
        await create_incident.create(
            title="Brute force", performed_by=USER_ID, alert_ids=[alert.id, unknown]
        )

    assert exc_info.value.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert exc_info.value.data["errors"] == [
        f"Alert with identifier '{unknown}' not found."
    ]
    # Checked before saving anything
    assert incident_repository.incidents == {}
    assert audit_repository.audit_logs == []
    assert (await alert_repository.get_by_id(alert.id)).incident_id is None
    assert unit_of_work.commits == 0
    assert unit_of_work.rollbacks == 1


async def test_create_with_alert_in_another_incident_raises_409(
    create_incident, alert_repository, unit_of_work
):
    other_incident = uuid4()
    alert = await make_alert(alert_repository)
    alert.attach_to_incident(other_incident)
    await alert_repository.update(alert)

    with pytest.raises(IncidentAlertConflictException) as exc_info:
        await create_incident.create(
            title="Brute force", performed_by=USER_ID, alert_ids=[alert.id]
        )

    assert exc_info.value.status_code == HTTPStatus.CONFLICT
    assert exc_info.value.data["errors"] == [
        f"Alert already belongs to incident '{other_incident}'."
    ]
    assert unit_of_work.commits == 0
    assert unit_of_work.rollbacks == 1


async def test_create_with_invalid_title_raises_domain_exception(
    create_incident, incident_repository, unit_of_work
):
    with pytest.raises(DomainException):
        await create_incident.create(title="ab", performed_by=USER_ID)

    assert incident_repository.incidents == {}
    assert unit_of_work.commits == 0


async def test_create_rolls_back_when_audit_log_fails(
    incident_repository, alert_repository, unit_of_work
):
    # RETO: the change and its audit log entry are saved in the same transaction
    audit_repository = AsyncMock()
    audit_repository.create.side_effect = RuntimeError("database down")
    create_incident = CreateIncident(
        incident_repository=incident_repository,
        alert_repository=alert_repository,
        audit_repository=audit_repository,
        unit_of_work=unit_of_work,
    )

    with pytest.raises(IncidentException):
        await create_incident.create(title="Brute force", performed_by=USER_ID)

    assert unit_of_work.commits == 0
    assert unit_of_work.rollbacks == 1
