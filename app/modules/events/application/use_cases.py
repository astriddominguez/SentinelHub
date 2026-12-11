from datetime import datetime
from uuid import UUID

from loguru import logger

from app.modules.events.application.exceptions import (
    EventException,
    EventIdNotFoundException,
    EventInvalidDateRangeException,
)
from app.modules.events.application.interfaces import IEventRepository
from app.modules.events.domain.entities import Event, EventList
from app.modules.events.domain.enums import EventType
from app.modules.shared.application.exceptions import (
    DomainException,
    StandardException,
)
from app.modules.shared.domain.entities import DomainError, Pagination


class EventUseCases:
    def __init__(self, repository: IEventRepository) -> None:
        self.repository = repository

    # CREATE
    async def create(self, event: Event) -> Event:
        try:
            logger.debug(
                f"Initializing create event use case for event {event.id} of type '{event.type.value}'."
            )

            event = await self.repository.create(event)

            logger.debug(
                f"Create event use case completed successfully for event {event.id}."
            )
            return event
        except StandardException:
            raise
        except DomainError as e:
            raise DomainException(e)
        except Exception as e:
            logger.opt(exception=e).error(
                "An unexpected error occurred during the create event use case."
            )
            raise EventException()

    # READ
    async def get_by_id(self, event_id: UUID) -> Event:
        try:
            logger.debug(f"Initializing get event by id use case for event {event_id}.")

            event = await self.repository.get_by_id(event_id)
            if event is None:
                logger.info(f"Event with id '{event_id}' not found. Raising exception.")
                raise EventIdNotFoundException(event_id=str(event_id))

            logger.debug(
                f"Get event by id use case completed successfully for event {event_id}."
            )
            return event
        except StandardException:
            raise
        except DomainError as e:
            raise DomainException(e)
        except Exception as e:
            logger.opt(exception=e).error(
                "An unexpected error occurred during the get event by id use case."
            )
            raise EventException()

    async def get_all(
        self,
        pagination: Pagination,
        event_type: EventType | None = None,
        user: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> EventList:
        try:
            logger.debug("Initializing get all events use case.")

            if start_date and end_date and start_date > end_date:
                logger.info(
                    "Start date is later than end date. Raising invalid date range exception."
                )
                raise EventInvalidDateRangeException()

            event_list = await self.repository.get_filtered(
                pagination=pagination,
                event_type=event_type,
                user=user,
                start_date=start_date,
                end_date=end_date,
            )

            logger.debug(
                f"Get all events use case completed. Found {len(event_list.items)} of {event_list.total} total."
            )
            return event_list
        except StandardException:
            raise
        except DomainError as e:
            raise DomainException(e)
        except Exception as e:
            logger.opt(exception=e).error(
                "An unexpected error occurred during the get all events use case."
            )
            raise EventException()
