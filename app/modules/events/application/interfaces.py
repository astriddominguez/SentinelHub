from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.modules.events.domain.entities import Event, EventList
from app.modules.events.domain.enums import EventType
from app.modules.shared.domain.entities import Pagination


class IEventRepository(Protocol):
    """
    Contract for event persistence and retrieval.
    """

    async def create(self, event: Event) -> Event:
        """Create an event"""
        ...

    async def get_by_id(self, event_id: UUID) -> Event | None:
        """Retrieve an event by its ID."""
        ...

    async def get_filtered(
        self,
        pagination: Pagination,
        event_type: EventType | None = None,
        user: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> EventList:
        """Retrieve events matching the provided filters."""
        ...
