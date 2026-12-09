from datetime import UTC, datetime
from ipaddress import IPv4Address
from uuid import UUID

import pytest

from app.modules.events.application.mappers import (
    document_entity_mapper,
    entity_document_mapper,
)
from app.modules.events.domain.entities import Event
from app.modules.events.domain.enums import EventType

# Fixed values, so the expected results are written as literals and do not
# repeat the mapper's own logic.
EVENT_ID = UUID("4e4ede68-8444-4e82-8ed8-73889f43253b")
# Microseconds on purpose: BSON dates keep only milliseconds.
TIMESTAMP = datetime(2026, 12, 9, 10, 30, 15, 123456, tzinfo=UTC)
TIMESTAMP_MS = datetime(2026, 12, 9, 10, 30, 15, 123000, tzinfo=UTC)
DETAILS = {"reason": "wrong_password", "user_agent": "..."}

# -------------------------
# Fixtures
# -------------------------


@pytest.fixture
def event() -> Event:
    return Event(
        id=EVENT_ID,
        type=EventType.LOGIN_FAILED,
        timestamp=TIMESTAMP,
        user="astriddominguez",
        source_ip=IPv4Address("192.168.1.10"),
        country="ES",
        details=DETAILS,
    )


@pytest.fixture
def document() -> dict:
    # A document as it comes back from MongoDB.
    return {
        "_id": "4e4ede68-8444-4e82-8ed8-73889f43253b",
        "type": "login_failed",
        "timestamp": TIMESTAMP_MS,
        "user": "astriddominguez",
        "source_ip": "192.168.1.10",
        "country": "ES",
        "details": DETAILS,
    }


# -------------------------
# Entity -> document
# -------------------------


def test_entity_document_mapper_converts_every_field(event, document):
    assert entity_document_mapper(event) == document


def test_entity_document_mapper_stores_plain_values(event):
    result = entity_document_mapper(event)

    # EventType is a str enum, so == "login_failed" alone would also pass with
    # the enum itself: check that the stored values are plain strings.
    assert type(result["_id"]) is str
    assert type(result["type"]) is str
    assert type(result["source_ip"]) is str


def test_entity_document_mapper_truncates_timestamp_to_milliseconds(event):
    result = entity_document_mapper(event)

    assert result["timestamp"] == TIMESTAMP_MS
    assert result["timestamp"].tzinfo is UTC


def test_entity_document_mapper_without_source_ip_stores_none(event):
    event.source_ip = None

    result = entity_document_mapper(event)

    assert result["source_ip"] is None


# -------------------------
# Document -> entity
# -------------------------


def test_document_entity_mapper_converts_every_field(document):
    result = document_entity_mapper(document)

    assert result.id == EVENT_ID
    assert result.type is EventType.LOGIN_FAILED
    assert result.timestamp == TIMESTAMP_MS
    assert result.user == "astriddominguez"
    assert result.source_ip == IPv4Address("192.168.1.10")
    assert result.country == "ES"
    assert result.details == DETAILS


def test_document_entity_mapper_without_optional_fields(document):
    for field in ("source_ip", "country", "details"):
        del document[field]

    result = document_entity_mapper(document)

    assert result.source_ip is None
    assert result.country is None
    assert result.details == {}


# -------------------------
# Round trip
# -------------------------


def test_round_trip_keeps_the_event(event):
    event.timestamp = TIMESTAMP_MS

    assert document_entity_mapper(entity_document_mapper(event)) == event
