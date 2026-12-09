from datetime import datetime
from typing import Any
from uuid import UUID

from loguru import logger
from pymongo import ASCENDING, DESCENDING
from pymongo.asynchronous.collection import AsyncCollection

from app.core.mongo import MongoDocument
from app.modules.events.application.exceptions import EventException
from app.modules.events.application.interfaces import IEventRepository
from app.modules.events.application.mappers import (
    document_entity_mapper,
    entity_document_mapper,
)
from app.modules.events.domain.entities import Event, EventList
from app.modules.events.domain.enums import EventType
from app.modules.shared.application.exceptions import StandardException
from app.modules.shared.domain.entities import Pagination
from app.modules.shared.domain.enums import SortOrder


class MongoEventRepository(IEventRepository):
    def __init__(self, collection: AsyncCollection[MongoDocument]) -> None:
        self.collection = collection

    # CREATE
    async def create(self, event: Event) -> Event:
        try:
            logger.info(
                f"Creating event '{event.id}' of type '{event.type.value}' for user '{event.user}' in database."
            )

            document = entity_document_mapper(event)
            await self.collection.insert_one(document)

            logger.info(f"Event '{event.id}' created successfully in database.")
            return document_entity_mapper(document)
        except StandardException:
            raise
        except Exception as e:
            logger.opt(exception=e).error(
                "An error occurred in the create event repository."
            )
            raise EventException()

    # READ
    async def get_by_id(self, event_id: UUID) -> Event | None:
        try:
            logger.info(f"Getting event '{event_id}' from database.")

            document = await self.collection.find_one({"_id": str(event_id)})

            logger.info(
                f"Event '{event_id}' {'found' if document else 'not found'} in database."
            )
            return document_entity_mapper(document) if document else None
        except StandardException:
            raise
        except Exception as e:
            logger.opt(exception=e).error(
                "An error occurred in the get event by id repository."
            )
            raise EventException()

    async def get_filtered(
        self,
        pagination: Pagination,
        event_type: EventType | None = None,
        user: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> EventList:
        try:
            logger.info("Getting filtered events from database.")

            # Only the filters that were provided become part of the query.
            query: dict[str, Any] = {}
            if event_type is not None:
                query["type"] = event_type.value
            if user is not None:
                query["user"] = user
            if start_date is not None or end_date is not None:
                timestamp_range: dict[str, datetime] = {}
                if start_date is not None:
                    timestamp_range["$gte"] = start_date
                if end_date is not None:
                    timestamp_range["$lte"] = end_date
                query["timestamp"] = timestamp_range

            direction = (
                ASCENDING if pagination.sort_order == SortOrder.ASC else DESCENDING
            )
            cursor = (
                self.collection.find(query)
                .sort("timestamp", direction)
                .skip(pagination.offset)
                .limit(pagination.per_page)
            )
            documents = await cursor.to_list()
            total = await self.collection.count_documents(query)

            event_list = EventList(
                items=[document_entity_mapper(document) for document in documents],
                total=total,
            )

            logger.info(
                f"Retrieved {len(event_list.items)} of {event_list.total} event(s) from database."
            )
            return event_list
        except StandardException:
            raise
        except Exception as e:
            logger.opt(exception=e).error(
                "An error occurred in the get filtered events repository."
            )
            raise EventException()
