from redis.asyncio import Redis

from app.core.settings import settings
from app.modules.detection.application.interfaces import (
    IEventCounter,
    IUsualCountryStore,
)


class RedisUsualCountryStore(IUsualCountryStore):
    """
    Stores each user's usual country in Redis, without expiry.

    Errors are not caught: they reach EvaluateEvent, which handles them.

    Warning: with REDIS_FLUSH_ON_STARTUP=true every restart wipes the usual
    countries, and the next successful login of each user becomes their usual
    country again.
    """

    def __init__(self, cache: Redis) -> None:
        self.cache = cache
        self.prefix = f"{settings.REDIS_NAMESPACE}:detection:usual_country:"

    def _usual_country(self, suffix: str) -> str:
        return f"{self.prefix}{suffix}"

    async def get(self, user: str) -> str | None:
        country = await self.cache.get(self._usual_country(user))
        if isinstance(country, bytes):
            return country.decode()
        return country

    async def set(self, user: str, country: str) -> None:
        await self.cache.set(self._usual_country(user), country)


class RedisEventCounter(IEventCounter):
    """
    Fixed-window event counter in Redis: one key per counter, which expires
    window_seconds after its first event.

    Errors are not caught: they reach EvaluateEvent, which handles them.
    """

    def __init__(self, cache: Redis) -> None:
        self.cache = cache
        self.prefix = f"{settings.REDIS_NAMESPACE}:detection:counter:"

    def _counter(self, suffix: str) -> str:
        return f"{self.prefix}{suffix}"

    async def increment(self, key: str, window_seconds: int) -> int:
        if window_seconds <= 0:
            raise ValueError("window_seconds must be positive")

        counter_key = self._counter(key)

        # INCR and EXPIRE travel together in one transaction: a crash between
        # them can't leave a counter without expiry. nx=True only sets the
        # expiry if the key has none, so later events don't extend the window.
        async with self.cache.pipeline(transaction=True) as pipe:
            pipe.incr(counter_key)
            pipe.expire(counter_key, window_seconds, nx=True)
            count, _ = await pipe.execute()

        return int(count)
