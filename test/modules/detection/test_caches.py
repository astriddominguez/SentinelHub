from collections.abc import AsyncIterator, Iterator

import anyio
import pytest
from redis.asyncio import Redis
from testcontainers.community.redis import RedisContainer

from app.modules.detection.infrastructure.caches import (
    RedisEventCounter,
    RedisUsualCountryStore,
)

REDIS_IMAGE = "redis:8.6-alpine"
USER = "jdoe"
KEY = f"brute_force:{USER}"
WINDOW_SECONDS = 60

pytestmark = pytest.mark.anyio

# -------------------------
# Fixtures
# -------------------------


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(scope="module")
def redis_container() -> Iterator[RedisContainer]:
    with RedisContainer(REDIS_IMAGE) as container:
        yield container


@pytest.fixture
async def redis_client(redis_container: RedisContainer) -> AsyncIterator[Redis]:
    client = Redis(
        host=redis_container.get_container_host_ip(),
        port=int(redis_container.get_exposed_port(6379)),
        decode_responses=True,
    )
    await client.flushdb()

    try:
        yield client
    finally:
        await client.aclose()


# -------------------------
# RedisUsualCountryStore
# -------------------------


async def test_get_returns_none_when_user_has_no_usual_country(
    redis_client: Redis,
) -> None:
    store = RedisUsualCountryStore(redis_client)

    assert await store.get(USER) is None


async def test_set_then_get_returns_the_country(redis_client: Redis) -> None:
    store = RedisUsualCountryStore(redis_client)

    await store.set(USER, "ES")

    assert await store.get(USER) == "ES"


async def test_usual_country_has_no_expiry(redis_client: Redis) -> None:
    store = RedisUsualCountryStore(redis_client)
    await store.set(USER, "ES")

    assert await redis_client.ttl(store._usual_country(USER)) == -1


# -------------------------
# RedisEventCounter
# -------------------------


async def test_increment_counts_each_event(redis_client: Redis) -> None:
    counter = RedisEventCounter(redis_client)

    assert await counter.increment(KEY, WINDOW_SECONDS) == 1
    assert await counter.increment(KEY, WINDOW_SECONDS) == 2
    assert await counter.increment(KEY, WINDOW_SECONDS) == 3


async def test_first_increment_sets_the_window_as_expiry(redis_client: Redis) -> None:
    counter = RedisEventCounter(redis_client)

    await counter.increment(KEY, WINDOW_SECONDS)

    assert 0 < await redis_client.ttl(counter._counter(KEY)) <= WINDOW_SECONDS


async def test_later_increments_do_not_extend_the_window(redis_client: Redis) -> None:
    counter = RedisEventCounter(redis_client)

    await counter.increment(KEY, WINDOW_SECONDS)
    await redis_client.expire(counter._counter(KEY), 5)

    await counter.increment(KEY, WINDOW_SECONDS)

    assert await redis_client.ttl(counter._counter(KEY)) <= 5


async def test_counter_restarts_after_the_window_expires(redis_client: Redis) -> None:
    counter = RedisEventCounter(redis_client)
    assert await counter.increment(KEY, 1) == 1

    # A bit longer than the window, so Redis has removed the key.
    await anyio.sleep(1.1)

    assert await counter.increment(KEY, 1) == 1
