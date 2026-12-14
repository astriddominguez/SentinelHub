# test/core/test_resources.py
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI

from app.core import resources


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def mocked_resources(monkeypatch: pytest.MonkeyPatch) -> dict[str, AsyncMock]:
    mocks = {
        name: AsyncMock()
        for name in (
            "init_database_client",
            "close_database_client",
            "init_cache_client",
            "close_cache_client",
            "init_mongo_client",
            "close_mongo_client",
        )
    }
    for name, mock in mocks.items():
        # se parchea donde se USA (resources), no donde se define (mongo)
        monkeypatch.setattr(resources, name, mock)
    monkeypatch.setattr(resources, "init_alembic_management", lambda: None)
    monkeypatch.setattr(
        resources.settings, "APPLICATION_ENVIRONMENT", "production"
    )  # sin ngrok
    return mocks


@pytest.mark.anyio
async def test_lifespan_opens_and_closes_mongo(
    mocked_resources: dict[str, AsyncMock],
) -> None:
    async with resources.lifespan(FastAPI()):
        mocked_resources["init_mongo_client"].assert_awaited_once()
        mocked_resources["close_mongo_client"].assert_not_awaited()

    mocked_resources["close_mongo_client"].assert_awaited_once()


@pytest.mark.anyio
async def test_startup_fails_if_mongo_is_down(
    mocked_resources: dict[str, AsyncMock],
) -> None:
    mocked_resources["init_mongo_client"].side_effect = ConnectionError("mongo down")

    with pytest.raises(ConnectionError):
        async with resources.lifespan(FastAPI()):
            pass

    mocked_resources[
        "close_database_client"
    ].assert_awaited_once()  # lo ya abierto se cierra


@pytest.mark.anyio
async def test_shutdown_closes_every_client_even_if_one_fails(
    mocked_resources: dict[str, AsyncMock],
) -> None:
    mocked_resources["close_mongo_client"].side_effect = ConnectionError("mongo down")

    with pytest.raises(ConnectionError):
        await resources.shutdown(FastAPI())

    mocked_resources["close_cache_client"].assert_awaited_once()
    mocked_resources["close_database_client"].assert_awaited_once()
