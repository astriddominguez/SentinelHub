from typing import Annotated

from fastapi import Depends
from pymongo.asynchronous.database import AsyncDatabase

from app.core.mongo import MongoDocument, get_mongo_database
from app.modules.events.application.interfaces import IEventRepository
from app.modules.events.application.use_cases import EventUseCases
from app.modules.events.infrastructure.repositories import MongoEventRepository

EVENTS_COLLECTION = "events"


def get_event_repository(
    database: Annotated[AsyncDatabase[MongoDocument], Depends(get_mongo_database)],
) -> IEventRepository:
    return MongoEventRepository(collection=database[EVENTS_COLLECTION])


def get_event_use_cases(
    repository: Annotated[IEventRepository, Depends(get_event_repository)],
) -> EventUseCases:
    return EventUseCases(repository=repository)
