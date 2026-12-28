from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.application.exceptions import AuditException
from app.modules.audit.domain.entities import AuditLog
from app.modules.audit.domain.enums import AuditAction, AuditEntity
from app.modules.audit.infrastructure.repositories import PostgresAuditRepository
from app.modules.shared.domain.entities import Pagination
from app.modules.shared.domain.enums import SortOrder
from test.factories import make_user_async

pytestmark = pytest.mark.anyio

ENTITY_ID = str(uuid4())

# -------------------------
# Fixtures
# -------------------------


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def repository(async_db_session: AsyncSession) -> PostgresAuditRepository:
    return PostgresAuditRepository(session=async_db_session)


def make_audit_log(**overrides: Any) -> AuditLog:
    data: dict[str, Any] = {
        "action": AuditAction.ALERT_STATUS_CHANGED,
        "entity": AuditEntity.ALERT,
        "entity_id": ENTITY_ID,
        "old_value": {"status": "new"},
        "new_value": {"status": "in_review"},
    }
    data.update(overrides)
    return AuditLog(**data)


# -------------------------
# create
# -------------------------


async def test_create_returns_audit_log_with_database_fields(repository):
    audit_log = make_audit_log()

    created = await repository.create(audit_log)

    # Filled on insert: the mapper must not send them as NULL
    assert created.id is not None
    assert created.created_at is not None
    # Kept from the entity
    assert created.user_id is None
    assert created.action == AuditAction.ALERT_STATUS_CHANGED
    assert created.entity == AuditEntity.ALERT
    assert created.entity_id == ENTITY_ID
    assert created.old_value == {"status": "new"}
    assert created.new_value == {"status": "in_review"}


async def test_create_returns_enums_not_strings(repository):
    # The table stores action and entity as plain strings: the mapper must
    # turn them back into enums.
    created = await repository.create(make_audit_log())

    assert isinstance(created.action, AuditAction)
    assert isinstance(created.entity, AuditEntity)


async def test_create_with_user(repository, async_db_session):
    # user_id is a foreign key to the users table: the user must exist
    user = await make_user_async(async_db_session)

    created = await repository.create(make_audit_log(user_id=user.id))

    assert created.user_id == user.id


async def test_create_keeps_the_given_created_at(repository):
    moment = datetime.now(UTC) - timedelta(days=1)

    created = await repository.create(make_audit_log(created_at=moment))

    assert created.created_at == moment


@pytest.mark.parametrize(
    "value",
    [None, "new", 3, ["a", "b"], {"status": "new", "assigned_to": None}],
)
async def test_create_stores_any_json_value(repository, value):
    created = await repository.create(make_audit_log(old_value=value, new_value=value))

    assert created.old_value == value
    assert created.new_value == value


async def test_create_with_unknown_user_raises_audit_exception(repository):
    # The foreign key fails on flush. The session is left unusable, so this
    # test does nothing else with it (the fixture rolls back at the end).
    with pytest.raises(AuditException):
        await repository.create(make_audit_log(user_id=uuid4()))


# -------------------------
# get_filtered
# -------------------------


async def test_get_filtered_without_params(repository):
    first = await repository.create(make_audit_log())
    second = await repository.create(make_audit_log(action=AuditAction.ALERT_ASSIGNED))

    result = await repository.get_filtered(Pagination())

    assert result.total == 2
    assert {audit_log.id for audit_log in result.items} == {first.id, second.id}


async def test_get_filtered_returns_empty_list_when_there_are_no_audit_logs(
    repository,
):
    result = await repository.get_filtered(Pagination())

    assert result.total == 0
    assert result.items == []


async def test_get_filtered_with_user_id(repository, async_db_session):
    user = await make_user_async(async_db_session)
    other_user = await make_user_async(async_db_session)
    expected = await repository.create(make_audit_log(user_id=user.id))
    await repository.create(make_audit_log(user_id=other_user.id))
    await repository.create(make_audit_log())  # no user

    result = await repository.get_filtered(Pagination(), user_id=user.id)

    assert result.total == 1
    assert result.items[0].id == expected.id


@pytest.mark.parametrize("action", list(AuditAction))
async def test_get_filtered_with_action(repository, action):
    expected = await repository.create(make_audit_log(action=action))
    for other_action in AuditAction:
        if other_action != action:
            await repository.create(make_audit_log(action=other_action))

    result = await repository.get_filtered(Pagination(), action=action)

    assert result.total == 1
    assert result.items[0].id == expected.id
    assert result.items[0].action == action


@pytest.mark.parametrize("entity", list(AuditEntity))
async def test_get_filtered_with_entity(repository, entity):
    expected = await repository.create(make_audit_log(entity=entity))
    for other_entity in AuditEntity:
        if other_entity != entity:
            await repository.create(make_audit_log(entity=other_entity))

    result = await repository.get_filtered(Pagination(), entity=entity)

    assert result.total == 1
    assert result.items[0].id == expected.id
    assert result.items[0].entity == entity


async def test_get_filtered_with_entity_id(repository):
    # The history of one alert: every change of it, none of the others
    first = await repository.create(make_audit_log())
    second = await repository.create(make_audit_log(action=AuditAction.ALERT_ASSIGNED))
    await repository.create(make_audit_log(entity_id=str(uuid4())))

    result = await repository.get_filtered(Pagination(), entity_id=ENTITY_ID)

    assert result.total == 2
    assert {audit_log.id for audit_log in result.items} == {first.id, second.id}


async def test_get_filtered_combines_filters(repository):
    expected = await repository.create(
        make_audit_log(action=AuditAction.ALERT_ASSIGNED, entity_id=ENTITY_ID)
    )
    # Each one matches only one of the two filters
    await repository.create(
        make_audit_log(action=AuditAction.ALERT_ASSIGNED, entity_id=str(uuid4()))
    )
    await repository.create(
        make_audit_log(action=AuditAction.ALERT_STATUS_CHANGED, entity_id=ENTITY_ID)
    )

    result = await repository.get_filtered(
        Pagination(), action=AuditAction.ALERT_ASSIGNED, entity_id=ENTITY_ID
    )

    assert result.total == 1
    assert result.items[0].id == expected.id


async def test_get_filtered_with_dates(repository):
    now = datetime.now(UTC)
    await repository.create(make_audit_log(created_at=now - timedelta(days=10)))
    expected = await repository.create(
        make_audit_log(created_at=now - timedelta(days=5))
    )
    await repository.create(make_audit_log(created_at=now))

    result = await repository.get_filtered(
        Pagination(),
        start_date=now - timedelta(days=6),
        end_date=now - timedelta(days=4),
    )

    assert result.total == 1
    assert result.items[0].id == expected.id


async def test_get_filtered_dates_are_inclusive(repository):
    moment = datetime.now(UTC) - timedelta(days=1)
    expected = await repository.create(make_audit_log(created_at=moment))

    result = await repository.get_filtered(
        Pagination(), start_date=moment, end_date=moment
    )

    assert result.total == 1
    assert result.items[0].id == expected.id


async def test_get_filtered_paginates_and_counts_every_match(repository):
    for _ in range(3):
        await repository.create(make_audit_log())

    first_page = await repository.get_filtered(Pagination(page=1, per_page=2))
    second_page = await repository.get_filtered(Pagination(page=2, per_page=2))

    # The total counts every match, not only the ones in the page
    assert first_page.total == second_page.total == 3
    assert len(first_page.items) == 2
    assert len(second_page.items) == 1
    first_ids = {audit_log.id for audit_log in first_page.items}
    assert second_page.items[0].id not in first_ids


async def test_get_filtered_page_past_the_end_keeps_the_total(repository):
    await repository.create(make_audit_log())

    result = await repository.get_filtered(Pagination(page=5))

    assert result.items == []
    assert result.total == 1


@pytest.mark.parametrize(
    ("sort_order", "expected_order"),
    [(SortOrder.DESC, ["newest", "oldest"]), (SortOrder.ASC, ["oldest", "newest"])],
)
async def test_get_filtered_sorts_by_created_at(repository, sort_order, expected_order):
    # Fixed created_at: with now() both could get almost the same time
    now = datetime.now(UTC)
    oldest = await repository.create(
        make_audit_log(created_at=now - timedelta(hours=1))
    )
    newest = await repository.create(make_audit_log(created_at=now))
    ids = {"oldest": oldest.id, "newest": newest.id}

    result = await repository.get_filtered(Pagination(sort_order=sort_order))

    assert [audit_log.id for audit_log in result.items] == [
        ids[name] for name in expected_order
    ]


# -------------------------
# Isolation
# -------------------------


async def test_each_test_starts_with_an_empty_table(repository):
    # Every test above created audit logs: if the rollback of async_db_session
    # did not work, this would find some of them.
    result = await repository.get_filtered(Pagination())

    assert result.total == 0
