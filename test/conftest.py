import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from dotenv import load_dotenv
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker
from testcontainers.community.postgres import PostgresContainer

# Load the test settings before any test module imports the application, so
# app.core.settings works without a real .env (for example, in CI).
# Environment variables take priority over the .env file in pydantic-settings,
# so the tests never use the developer's local credentials.
load_dotenv(Path(__file__).resolve().parent.parent / ".env.test", override=True)


# ---------------------------------------------------------------------
# PostgreSQL (testcontainers)
# ---------------------------------------------------------------------
POSTGRES_VERSION = os.getenv("POSTGRES_VERSION", "17-alpine")


@pytest.fixture(scope="session")
def postgres_container() -> Iterator[PostgresContainer]:
    # Same PostgreSQL version as docker-compose; started only if a test needs it.
    with PostgresContainer(f"postgres:{POSTGRES_VERSION}") as postgres:
        yield postgres


@pytest.fixture(scope="session")
def engine(postgres_container: PostgresContainer) -> Iterator[Engine]:
    # Imported here, not at the top: the application must only be loaded after
    # load_dotenv() above has set the test settings.
    from app.core.models import Base

    engine = create_engine(postgres_container.get_connection_url())
    # app.core.models registers every model, so this is the same schema
    # that the Alembic migrations create.
    Base.metadata.create_all(engine)

    try:
        yield engine
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture
def db_session(engine: Engine) -> Iterator[Session]:
    connection = engine.connect()
    # One transaction per test, rolled back at the end: tests stay isolated.
    transaction = connection.begin()
    session = sessionmaker(bind=connection, join_transaction_mode="create_savepoint")()

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()
