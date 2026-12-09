from uuid import UUID

from app.core.mongo import MongoDocument
from app.modules.events.domain.entities import Event
from app.modules.events.domain.enums import EventType


def entity_document_mapper(event: Event) -> MongoDocument:
    # The domain UUID is the document _id, stored as a string: the Mongo client
    # has no uuidRepresentation configured, so native UUIDs cannot be encoded.
    return {
        "_id": str(event.id),
        "type": event.type.value,
        # BSON dates have millisecond precision: truncate here so the stored
        # value and the returned entity are the same.
        "timestamp": event.timestamp.replace(
            microsecond=event.timestamp.microsecond // 1000 * 1000
        ),
        "user": event.user,
        "source_ip": str(event.source_ip) if event.source_ip is not None else None,
        "country": event.country,
        "details": event.details,
    }


def document_entity_mapper(document: MongoDocument) -> Event:
    return Event(
        id=UUID(document["_id"]),
        type=EventType(document["type"]),
        timestamp=document["timestamp"],
        user=document["user"],
        # Event.__post_init__ turns the stored string back into an IP address.
        source_ip=document.get("source_ip"),
        country=document.get("country"),
        details=document.get("details") or {},
    )
