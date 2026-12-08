from datetime import datetime

from app.modules.events.application.exceptions import EventInvalidDateRangeException
from app.modules.events.application.interfaces import IEventRepository
from app.modules.events.domain.entities import Event, EventList
from app.modules.events.domain.enums import EventType
from app.modules.shared.domain.entities import Pagination


class CreateEvent:
    """Use case for creating an event."""

    def __init__(self, repository: IEventRepository) -> None:
        self.repository = repository

    async def execute(self, event: Event) -> Event:
        return await self.repository.create(event)


class ListEvents:
    """Use case for listing events with optional filters"""

    def __init__(self, repository: IEventRepository) -> None:
        self.repository = repository

    async def execute(
        self,
        pagination: Pagination,
        event_type: EventType | None = None,
        user: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> EventList:

        if start_date and end_date and start_date > end_date:
            raise EventInvalidDateRangeException()

        return await self.repository.get_filtered(
            pagination=pagination,
            event_type=event_type,
            user=user,
            start_date=start_date,
            end_date=end_date,
        )
