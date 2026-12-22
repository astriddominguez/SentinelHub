from app.modules.detection.application.interfaces import (
    IEventCounter,
    IUsualCountryStore,
)


class InMemoryEventCounter(IEventCounter):
    """
    IEventCounter kept in a dict.

    The window is ignored on purpose: counters never expire, so a test can send
    6 failed logins without waiting. Expiry is tested with RedisEventCounter.
    """

    def __init__(self) -> None:
        self.counts: dict[str, int] = {}
        # Lets a test check which window the use case asked for
        self.last_window_seconds: int | None = None

    async def increment(self, key: str, window_seconds: int) -> int:
        self.counts[key] = self.counts.get(key, 0) + 1
        self.last_window_seconds = window_seconds
        return self.counts[key]


class InMemoryUsualCountryStore(IUsualCountryStore):
    """
    IUsualCountryStore kept in a dict.

    It doesn't decide anything: keeping only the first country is the use
    case's job, so a test checks the use case and not this fake.
    """

    def __init__(self) -> None:
        self.countries: dict[str, str] = {}

    async def get(self, user: str) -> str | None:
        return self.countries.get(user)

    async def set(self, user: str, country: str) -> None:
        self.countries[user] = country
