from datetime import datetime
from uuid import UUID

from app.modules.events.application.interfaces import IEventRepository
from app.modules.events.domain.entities import Event, EventList
from app.modules.events.domain.enums import EventType
from app.modules.shared.domain.entities import Pagination
from app.modules.shared.domain.enums import SortOrder


class InMemoryEventRepository(IEventRepository):
    """IEventRepository that keeps the events in a dict, for tests without MongoDB.

    It mirrors the behaviour of MongoEventRepository: inclusive date range,
    sorting by timestamp, and a total that counts every match, not only the page.
    """

    def __init__(self) -> None:
        self.events: dict[UUID, Event] = {}

    # CREATE
    async def create(self, event: Event) -> Event:
        self.events[event.id] = event
        return event

    # READ
    async def get_by_id(self, event_id: UUID) -> Event | None:
        return self.events.get(event_id)

    async def get_filtered(
        self,
        pagination: Pagination,
        event_type: EventType | None = None,
        user: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> EventList:
        # Only the filters that were provided are applied.
        matches = [
            event
            for event in self.events.values()
            if (event_type is None or event.type is event_type)
            and (user is None or event.user == user)
            and (start_date is None or event.timestamp >= start_date)
            and (end_date is None or event.timestamp <= end_date)
        ]

        matches.sort(
            key=lambda event: event.timestamp,
            reverse=pagination.sort_order == SortOrder.DESC,
        )

        start = pagination.offset
        page = matches[start : start + pagination.per_page]

        return EventList(items=page, total=len(matches))
