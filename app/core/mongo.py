from collections.abc import AsyncIterator
from typing import Any

from loguru import logger
from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import PyMongoError

from app.core.settings import settings
from app.modules.shared.application.exceptions import StandardException

MongoDocument = dict[str, Any]

# AsyncMongoClient is bound to the event loop it runs on, so it is created inside
# init_mongo_client() (called from the application lifespan) and never at import time.
_mongo_client: AsyncMongoClient[MongoDocument] | None = None


def _create_mongo_client() -> AsyncMongoClient[MongoDocument]:
    # The application authenticates with its own least-privilege user (readWrite on
    # its database only), never with the root user.
    return AsyncMongoClient(
        host=settings.MONGODB_HOST,
        port=settings.MONGODB_PORT,
        username=settings.MONGODB_USERNAME,
        password=settings.MONGODB_PASSWORD,
        authSource=settings.MONGODB_DATABASE,
        tls=settings.MONGODB_TLS,
        tz_aware=True,
        connectTimeoutMS=settings.MONGODB_CONNECTION_TIMEOUT_SECONDS * 1000,
        serverSelectionTimeoutMS=settings.MONGODB_CONNECTION_TIMEOUT_SECONDS * 1000,
        socketTimeoutMS=settings.MONGODB_SOCKET_TIMEOUT_SECONDS * 1000,
        maxPoolSize=settings.MONGODB_MAX_CONNECTIONS,
        appname=settings.APPLICATION_TITLE,
    )


def get_mongo_client() -> AsyncMongoClient[MongoDocument]:
    if _mongo_client is None:
        raise RuntimeError(
            "MongoDB client is not initialized. Call init_mongo_client() first."
        )
    return _mongo_client


def get_mongo_database_instance() -> AsyncDatabase[MongoDocument]:
    return get_mongo_client()[settings.MONGODB_DATABASE]


async def get_mongo_database() -> AsyncIterator[AsyncDatabase[MongoDocument]]:
    try:
        yield get_mongo_database_instance()
    except StandardException:
        raise
    except PyMongoError as e:
        logger.opt(exception=e).error("A MongoDB error occurred during the operation.")
        raise
    except Exception as e:
        logger.opt(exception=e).error(
            "An unexpected error occurred during the MongoDB operation."
        )
        raise


# mongo connection for resources
async def init_mongo_client() -> None:
    global _mongo_client

    if _mongo_client is not None:
        return

    client = _create_mongo_client()
    try:
        logger.info("Establishing MongoDB connection.")

        await client[settings.MONGODB_DATABASE].command("ping")

        _mongo_client = client
        logger.info("MongoDB connection established successfully.")
    except PyMongoError as e:
        await client.close()
        logger.opt(exception=e).error("An error occurred while initializing MongoDB.")
        raise
    except Exception as e:
        await client.close()
        logger.opt(exception=e).error(
            "An unexpected error occurred while initializing MongoDB."
        )
        raise


async def close_mongo_client() -> None:
    global _mongo_client

    if _mongo_client is None:
        return

    client, _mongo_client = _mongo_client, None
    try:
        await client.close()

        logger.info("MongoDB connection closed successfully.")
    except PyMongoError as e:
        logger.opt(exception=e).error(
            "An error occurred while closing the MongoDB connection."
        )
        raise
    except Exception as e:
        logger.opt(exception=e).error(
            "An unexpected error occurred while closing the MongoDB connection."
        )
        raise
