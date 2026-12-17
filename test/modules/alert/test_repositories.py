from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.alert.domain.entities import Alert
from app.modules.alert.domain.enums import AlertSeverity, AlertStatus
from app.modules.alert.infrastructure.repositories import PostgresAlertRepository

pytestmark = pytest.mark.anyio

RULE = "brute_force"
SUBJECT = "jdoe"

# -------------------------
# Fixtures
# -------------------------


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def repository(async_db_session: AsyncSession) -> PostgresAlertRepository:
    return PostgresAlertRepository(session=async_db_session)


def make_alert(**overrides: Any) -> Alert:
    data: dict[str, Any] = {
        "rule": RULE,
        "severity": AlertSeverity.HIGH,
        "subject": SUBJECT,
        "event_ids": [uuid4(), uuid4()],
    }
    data.update(overrides)
    return Alert(**data)


# -------------------------
# create
# -------------------------


async def test_create_returns_alert_with_database_fields(repository):
    alert = make_alert()

    created = await repository.create(alert)

    # Filled by PostgreSQL
    assert created.id is not None
    assert created.created_at is not None
    assert created.updated_at is not None
    assert created.is_active is True
    # Kept from the entity
    assert created.rule == RULE
    assert created.severity == AlertSeverity.HIGH
    assert created.status == AlertStatus.NEW
    assert created.subject == SUBJECT
    assert created.event_ids == alert.event_ids
    assert created.assigned_to is None
    assert created.incident_id is None


# -------------------------
# get_by_id
# -------------------------


async def test_get_by_id_returns_the_saved_alert(repository):
    created = await repository.create(make_alert())

    found = await repository.get_by_id(created.id)

    assert found == created
    assert found.created_at == created.created_at


async def test_get_by_id_returns_none_when_it_does_not_exist(repository):
    assert await repository.get_by_id(uuid4()) is None


# -------------------------
# get_open_by_rule_and_subject
# -------------------------


@pytest.mark.parametrize("status", [AlertStatus.NEW, AlertStatus.IN_REVIEW])
async def test_get_open_returns_open_alert(repository, status):
    created = await repository.create(make_alert(status=status))

    found = await repository.get_open_by_rule_and_subject(RULE, SUBJECT)

    assert found == created


@pytest.mark.parametrize("status", [AlertStatus.RESOLVED, AlertStatus.FALSE_POSITIVE])
async def test_get_open_ignores_closed_alerts(repository, status):
    # A closed alert must not stop a new attack from creating a new alert
    await repository.create(make_alert(status=status))

    assert await repository.get_open_by_rule_and_subject(RULE, SUBJECT) is None


async def test_get_open_ignores_other_rules(repository):
    await repository.create(make_alert(rule="privilege_escalation"))

    assert await repository.get_open_by_rule_and_subject(RULE, SUBJECT) is None


async def test_get_open_ignores_other_subjects(repository):
    await repository.create(make_alert(subject="another_user"))

    assert await repository.get_open_by_rule_and_subject(RULE, SUBJECT) is None


async def test_get_open_returns_none_when_there_are_no_alerts(repository):
    assert await repository.get_open_by_rule_and_subject(RULE, SUBJECT) is None


async def test_get_open_returns_most_recent_when_there_are_several(repository):
    # Two events processed at the same time can create two open alerts
    now = datetime.now(UTC)
    await repository.create(make_alert(created_at=now - timedelta(minutes=5)))
    newest = await repository.create(make_alert(created_at=now))

    found = await repository.get_open_by_rule_and_subject(RULE, SUBJECT)

    assert found.id == newest.id


async def test_get_open_finds_open_alert_among_closed_ones(repository):
    await repository.create(make_alert(status=AlertStatus.RESOLVED))
    open_alert = await repository.create(make_alert(status=AlertStatus.IN_REVIEW))

    found = await repository.get_open_by_rule_and_subject(RULE, SUBJECT)

    assert found.id == open_alert.id


# -------------------------
# Isolation
# -------------------------


async def test_each_test_starts_with_an_empty_table(repository):
    # Every test above created alerts for RULE and SUBJECT: if the rollback of
    # async_db_session did not work, this would find one of them.
    assert await repository.get_open_by_rule_and_subject(RULE, SUBJECT) is None
