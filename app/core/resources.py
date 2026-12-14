from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from loguru import logger

from app.core.cache import (
    close_cache_client,
    flush_cache_namespace,
    init_cache_client,
)
from app.core.database import (
    close_database_client,
    init_database_client,
)
from app.core.logging import init_loguru
from app.core.migrations import init_alembic_management
from app.core.mongo import close_mongo_client, init_mongo_client
from app.core.settings import settings
from app.modules.shared.domain.enums import ApplicationEnvironment
from app.modules.websocket.infrastructure.services import ConnectionManager


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator:
    try:
        await startup(app)
        yield
    finally:
        await shutdown(app)


async def startup(app: FastAPI) -> None:
    try:
        init_loguru()
        logger.info(f"Starting {settings.APPLICATION_TITLE}...")

        if settings.APPLICATION_ENVIRONMENT == ApplicationEnvironment.DEV:
            logger.warning(
                "Running in development mode, this is not recommended for production!"
            )

            # ngrok is optional: it only starts when a token is configured.
            if settings.NGROK_AUTH_TOKEN:
                import ngrok

                logger.info("Initializing ngrok")
                ngrok.set_auth_token(settings.NGROK_AUTH_TOKEN)  # type: ignore[attr-defined]

                listener = await ngrok.forward(addr=settings.APPLICATION_PORT)  # type: ignore[misc]
                logger.info(
                    f"Ngrok initialized successfully, public URL: {listener.url()}"
                )
            else:
                logger.info("NGROK_AUTH_TOKEN is empty, skipping ngrok.")

            app.mount("/devtools", StaticFiles(directory="scripts"), name="devtools")
            logger.info("Dev tools mounted at /devtools.")

        await init_database_client()
        logger.info("Database client initialized successfully.")

        await init_mongo_client()
        logger.info("MongoDB client initialized successfully.")

        await init_cache_client()
        logger.info("Cache client initialized successfully.")

        if settings.REDIS_FLUSH_ON_STARTUP:
            await flush_cache_namespace()
            logger.info("Cache namespace cleared on startup.")

        init_alembic_management()
        logger.info("Migration management initialized successfully.")

        app.state.connection_manager = ConnectionManager()
        logger.info("WebSocket connection manager initialized successfully.")

        logger.info(f"{settings.APPLICATION_TITLE} is ready to serve requests.")
    except Exception as e:
        logger.opt(exception=e).error(
            f"An error occurred during startup of {settings.APPLICATION_TITLE}."
        )
        raise


async def shutdown(_app: FastAPI) -> None:
    logger.info("Shutting down application...")

    # Each client is closed on its own: a failure closing one must not leave the
    # others open. The first error is raised once every client has been tried.
    first_error: Exception | None = None
    for name, close in (
        ("MongoDB", close_mongo_client),
        ("Cache", close_cache_client),
        ("Database", close_database_client),
    ):
        try:
            await close()
            logger.info(f"{name} client closed successfully.")
        except Exception as e:
            logger.opt(exception=e).error(
                f"An error occurred while closing the {name} client."
            )
            first_error = first_error or e

    if first_error is not None:
        raise first_error

    logger.info(f"{settings.APPLICATION_TITLE} has been shut down successfully.")
