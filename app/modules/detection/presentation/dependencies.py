from loguru import logger
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import redis_client
from app.core.database import PGAsyncSession
from app.modules.alert.infrastructure.repositories import PostgresAlertRepository
from app.modules.detection.application.use_cases import EvaluateEvent
from app.modules.detection.domain.rules.brute_force import BruteForceRule
from app.modules.detection.domain.rules.privilege_escalation import (
    PrivilegeEscalationRule,
)
from app.modules.detection.domain.rules.unusual_access import UnusualAccessRule
from app.modules.detection.infrastructure.caches import (
    RedisEventCounter,
    RedisUsualCountryStore,
)
from app.modules.events.domain.entities import Event


def build_evaluate_event(session: AsyncSession, cache: Redis) -> EvaluateEvent:
    return EvaluateEvent(
        rules=[BruteForceRule(), PrivilegeEscalationRule(), UnusualAccessRule()],
        event_counter=RedisEventCounter(cache=cache),
        usual_country_store=RedisUsualCountryStore(cache=cache),
        alert_repository=PostgresAlertRepository(session=session),
    )


async def evaluate_event_in_background(event: Event) -> None:
    """
    Evaluate an event after the API has answered (FastAPI BackgroundTasks).

    It opens its own database session: the request's session (get_async_session)
    is already closed when a background task runs. Errors are logged and not
    raised again, because nobody is waiting for the response any more.
    """
    async with PGAsyncSession() as session:
        evaluate_event = build_evaluate_event(session=session, cache=redis_client)

        try:
            await evaluate_event.evaluate(event)
            await session.commit()
        except Exception:
            await session.rollback()
            # Only the event id: the user is personal data.
            logger.error(
                f"Detection failed for event {event.id}. No alerts were saved."
            )
