import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.alert.infrastructure.repositories import PostgresAlertRepository
from app.modules.shared.infrastructure.repositories import SQLAlchemyUnitOfWork
from test.modules.alert.test_repositories import make_alert

pytestmark = pytest.mark.anyio

# -------------------------
# Fixtures
# -------------------------


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def alert_repository(async_db_session: AsyncSession) -> PostgresAlertRepository:
    return PostgresAlertRepository(session=async_db_session)


@pytest.fixture
def unit_of_work(async_db_session: AsyncSession) -> SQLAlchemyUnitOfWork:
    return SQLAlchemyUnitOfWork(session=async_db_session)


# -------------------------
# Commit
# -------------------------


async def test_commit_keeps_the_changes(alert_repository, unit_of_work):
    # The repository only flushes: the alert is sent but not saved for good
    created = await alert_repository.create(make_alert())

    await unit_of_work.commit()
    # The same session sees flushed changes even without a commit, so finding
    # the alert would prove nothing: a rollback after the commit must not undo
    # it, which only happens if the commit really saved it.
    await unit_of_work.rollback()

    assert await alert_repository.get_by_id(created.id) is not None


async def test_rollback_discards_the_changes(alert_repository, unit_of_work):
    created = await alert_repository.create(make_alert())

    await unit_of_work.rollback()

    assert await alert_repository.get_by_id(created.id) is None
