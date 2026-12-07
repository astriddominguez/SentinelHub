from collections.abc import AsyncIterator, Iterator

import pytest
from pymongo import MongoClient
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import OperationFailure
from testcontainers.community.mongodb import MongoDbContainer

from app.core.mongo import (
    MongoDocument,
    close_mongo_client,
    get_mongo_client,
    get_mongo_database_instance,
    init_mongo_client,
)
from app.core.settings import settings

MONGO_IMAGE = "mongo:9.0.8"
APP_USERNAME = "sentinelhub_test_app"
APP_PASSWORD = "sentinelhub_test_password"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(scope="module")
def mongo_container() -> Iterator[MongoDbContainer]:
    with MongoDbContainer(MONGO_IMAGE, username="root", password="root") as container:
        # Same least-privilege user that docker/mongodb/init-app-user.js creates.
        root_client: MongoClient[MongoDocument]
        with MongoClient(container.get_connection_url()) as root_client:
            root_client[settings.MONGODB_DATABASE].command(
                "createUser",
                APP_USERNAME,
                pwd=APP_PASSWORD,
                roles=[{"role": "readWrite", "db": settings.MONGODB_DATABASE}],
            )
        yield container


@pytest.fixture
async def mongo_database(
    mongo_container: MongoDbContainer, monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[AsyncDatabase[MongoDocument]]:
    monkeypatch.setattr(
        settings, "MONGODB_HOST", mongo_container.get_container_host_ip()
    )
    monkeypatch.setattr(
        settings, "MONGODB_PORT", int(mongo_container.get_exposed_port(27017))
    )
    monkeypatch.setattr(settings, "MONGODB_USERNAME", APP_USERNAME)
    monkeypatch.setattr(settings, "MONGODB_PASSWORD", APP_PASSWORD)

    await init_mongo_client()
    try:
        yield get_mongo_database_instance()
    finally:
        await close_mongo_client()


@pytest.mark.anyio
async def test_mongodb_connection(
    mongo_database: AsyncDatabase[MongoDocument],
) -> None:
    result = await mongo_database.command("ping")

    assert result["ok"] == 1.0


@pytest.mark.anyio
async def test_app_user_can_read_and_write_its_database(
    mongo_database: AsyncDatabase[MongoDocument],
) -> None:
    collection = mongo_database["_test_connection"]

    try:
        inserted = await collection.insert_one({"check": True})
        found = await collection.find_one({"_id": inserted.inserted_id})

        assert found is not None
        assert found["check"] is True
    finally:
        await collection.drop()


@pytest.mark.anyio
async def test_app_user_cannot_write_other_databases(
    mongo_database: AsyncDatabase[MongoDocument],
) -> None:
    other_database = get_mongo_client()["_not_allowed"]

    with pytest.raises(OperationFailure):
        await other_database["x"].insert_one({"check": True})


def test_client_is_not_available_before_init() -> None:
    with pytest.raises(RuntimeError):
        get_mongo_client()
