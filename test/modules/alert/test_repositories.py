from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.alert.domain.entities import Alert
from app.modules.alert.domain.enums import AlertSeverity, AlertStatus
from app.modules.alert.infrastructure.repositories import PostgresAlertRepository
from app.modules.shared.domain.entities import Pagination
from app.modules.shared.domain.enums import SortOrder
from test.factories import make_user_async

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
# get_filtered
# -------------------------


async def test_get_filtered_without_params(repository):
    first = await repository.create(make_alert())
    second = await repository.create(make_alert(subject="other_user"))

    result = await repository.get_filtered(Pagination())

    assert result.total == 2
    assert {alert.id for alert in result.items} == {first.id, second.id}


async def test_get_filtered_returns_empty_list_when_there_are_no_alerts(repository):
    result = await repository.get_filtered(Pagination())

    assert result.total == 0
    assert result.items == []


@pytest.mark.parametrize(
    ("status", "other_status"),
    [
        (AlertStatus.NEW, AlertStatus.IN_REVIEW),
        (AlertStatus.IN_REVIEW, AlertStatus.RESOLVED),
        (AlertStatus.RESOLVED, AlertStatus.FALSE_POSITIVE),
        (AlertStatus.FALSE_POSITIVE, AlertStatus.NEW),
    ],
)
async def test_get_filtered_with_status(repository, status, other_status):
    expected = await repository.create(make_alert(status=status))
    await repository.create(make_alert(status=other_status))

    result = await repository.get_filtered(Pagination(), status=status)

    assert result.total == 1
    assert result.items[0].id == expected.id


async def test_get_filtered_with_severity(repository):
    expected = await repository.create(make_alert(severity=AlertSeverity.CRITICAL))
    await repository.create(make_alert(severity=AlertSeverity.LOW))

    result = await repository.get_filtered(
        Pagination(), severity=AlertSeverity.CRITICAL
    )

    assert result.total == 1
    assert result.items[0].id == expected.id


async def test_get_filtered_with_assigned_to(repository, async_db_session):
    # assigned_to is a foreign key to the users table: the analysts must exist
    analyst = await make_user_async(async_db_session)
    other_analyst = await make_user_async(async_db_session)
    expected = await repository.create(make_alert(assigned_to=analyst.id))
    await repository.create(make_alert(assigned_to=other_analyst.id))
    await repository.create(make_alert())  # not assigned

    result = await repository.get_filtered(Pagination(), assigned_to=analyst.id)

    assert result.total == 1
    assert result.items[0].id == expected.id


async def test_get_filtered_combines_filters(repository):
    expected = await repository.create(
        make_alert(status=AlertStatus.NEW, severity=AlertSeverity.HIGH)
    )
    # Each one matches only one of the two filters
    await repository.create(
        make_alert(status=AlertStatus.NEW, severity=AlertSeverity.LOW)
    )
    await repository.create(
        make_alert(status=AlertStatus.RESOLVED, severity=AlertSeverity.HIGH)
    )

    result = await repository.get_filtered(
        Pagination(), status=AlertStatus.NEW, severity=AlertSeverity.HIGH
    )

    assert result.total == 1
    assert result.items[0].id == expected.id


async def test_get_filtered_with_dates(repository):
    now = datetime.now(UTC)
    await repository.create(make_alert(created_at=now - timedelta(days=10)))
    expected = await repository.create(make_alert(created_at=now - timedelta(days=5)))
    await repository.create(make_alert(created_at=now))

    result = await repository.get_filtered(
        Pagination(),
        start_date=now - timedelta(days=6),
        end_date=now - timedelta(days=4),
    )

    assert result.total == 1
    assert result.items[0].id == expected.id


async def test_get_filtered_dates_are_inclusive(repository):
    moment = datetime.now(UTC) - timedelta(days=1)
    expected = await repository.create(make_alert(created_at=moment))

    result = await repository.get_filtered(
        Pagination(), start_date=moment, end_date=moment
    )

    assert result.total == 1
    assert result.items[0].id == expected.id


async def test_get_filtered_ignores_inactive_alerts(repository):
    active = await repository.create(make_alert())
    inactive = make_alert(subject="deleted_user")
    inactive.deactivate()
    await repository.create(inactive)

    result = await repository.get_filtered(Pagination())

    assert result.total == 1
    assert result.items[0].id == active.id


async def test_get_filtered_paginates_and_counts_every_match(repository):
    for _ in range(3):
        await repository.create(make_alert())

    first_page = await repository.get_filtered(Pagination(page=1, per_page=2))
    second_page = await repository.get_filtered(Pagination(page=2, per_page=2))

    # The total counts every match, not only the ones in the page
    assert first_page.total == second_page.total == 3
    assert len(first_page.items) == 2
    assert len(second_page.items) == 1
    first_ids = {alert.id for alert in first_page.items}
    assert second_page.items[0].id not in first_ids


async def test_get_filtered_page_past_the_end_keeps_the_total(repository):
    await repository.create(make_alert())

    result = await repository.get_filtered(Pagination(page=5))

    assert result.items == []
    assert result.total == 1


@pytest.mark.parametrize(
    ("sort_order", "expected_order"),
    [(SortOrder.DESC, ["newest", "oldest"]), (SortOrder.ASC, ["oldest", "newest"])],
)
async def test_get_filtered_sorts_by_created_at(repository, sort_order, expected_order):
    now = datetime.now(UTC)
    oldest = await repository.create(make_alert(created_at=now - timedelta(hours=1)))
    newest = await repository.create(make_alert(created_at=now))
    ids = {"oldest": oldest.id, "newest": newest.id}

    result = await repository.get_filtered(Pagination(sort_order=sort_order))

    assert [alert.id for alert in result.items] == [
        ids[name] for name in expected_order
    ]


# -------------------------
# Isolation
# -------------------------


async def test_each_test_starts_with_an_empty_table(repository):
    # Every test above created alerts for RULE and SUBJECT: if the rollback of
    # async_db_session did not work, this would find one of them.
    assert await repository.get_open_by_rule_and_subject(RULE, SUBJECT) is None
