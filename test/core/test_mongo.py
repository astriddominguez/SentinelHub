from collections.abc import AsyncIterator

import pytest
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import OperationFailure

from app.core.mongo import (
    MongoDocument,
    close_mongo_client,
    get_mongo_client,
    get_mongo_database_instance,
    init_mongo_client,
)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def mongo_database() -> AsyncIterator[AsyncDatabase[MongoDocument]]:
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
