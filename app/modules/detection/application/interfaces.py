from typing import Protocol


class IEventCounter(Protocol):
    """
    Counts events within a time window.

    The window starts with the first event and the counter resets when it
    expires (fixed window, not sliding): a burst split across two windows
    is not counted together.
    """

    async def increment(self, key: str, window_seconds: int) -> int:
        """
        Add one to the counter of 'key' and return the new total.

        The counter expires window_seconds after its first event.
        """
        ...


class IUsualCountryStore(Protocol):
    """
    Remembers the usual country of each user.

    The use case decides what "usual" means: it is the country of the user's
    first successful login.
    """

    async def get(self, user: str) -> str | None:
        """Return the usual country of the user, or None if it is not known yet."""
        ...

    async def set(self, user: str, country: str) -> None:
        """Store the usual country of the user."""
        ...
