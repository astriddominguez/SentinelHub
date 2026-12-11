from datetime import UTC, datetime
from ipaddress import IPv4Address
from uuid import UUID

import pytest

from app.modules.events.application.mappers import (
    create_entity_mapper,
    document_entity_mapper,
    entities_get_all_mapper,
    entity_create_mapper,
    entity_document_mapper,
    entity_get_mapper,
    get_all_entity_mapper,
)
from app.modules.events.domain.entities import Event, EventList
from app.modules.events.domain.enums import EventType
from app.modules.events.presentation.schemas import (
    CreateEventResponse,
    CreateRequest,
    EventFilterParams,
    GetAllResponse,
    GetResponse,
)
from app.modules.shared.domain.entities import Pagination
from app.modules.shared.domain.enums import SortOrder
from app.modules.shared.presentation.schemas import PaginationParams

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


def filter_params(sort_order=SortOrder.DESC, page=1, limit=20) -> EventFilterParams:
    # Outside FastAPI the Query(...) defaults are not resolved: pass every value.
    return EventFilterParams(
        pagination=PaginationParams(sort_order=sort_order, page=page, limit=limit),
        event_type=None,
        user=None,
        start_date=None,
        end_date=None,
    )


# -------------------------
# CreateRequest -> entity
# -------------------------


def test_create_entity_mapper_converts_every_field():
    payload = CreateRequest(
        type=EventType.LOGIN_SUCCESS,
        user="astrid",
        source_ip=IPv4Address("192.168.1.10"),
        country="ES",
        details={"browser": "Chrome"},
    )

    result = create_entity_mapper(payload)

    assert isinstance(result, Event)
    assert result.type is EventType.LOGIN_SUCCESS
    assert result.user == "astrid"
    assert result.source_ip == IPv4Address("192.168.1.10")
    assert result.country == "ES"
    assert result.details == {"browser": "Chrome"}


def test_create_entity_mapper_generates_id_and_timestamp():
    before = datetime.now(UTC)

    result = create_entity_mapper(
        CreateRequest(type=EventType.LOGIN_SUCCESS, user="astrid")
    )

    assert isinstance(result.id, UUID)
    assert before <= result.timestamp <= datetime.now(UTC)
    assert result.timestamp.tzinfo is UTC


def test_create_entity_mapper_gives_each_event_its_own_id():
    payload = CreateRequest(type=EventType.LOGIN_SUCCESS, user="astrid")

    assert create_entity_mapper(payload).id != create_entity_mapper(payload).id


def test_create_entity_mapper_without_optional_fields():
    result = create_entity_mapper(
        CreateRequest(type=EventType.LOGIN_SUCCESS, user="astrid")
    )

    assert result.source_ip is None
    assert result.country is None
    assert result.details == {}


# -------------------------
# Entity -> responses
# -------------------------


def test_entity_create_mapper_returns_id_and_timestamp(event):
    result = entity_create_mapper(event)

    assert result == CreateEventResponse(id=EVENT_ID, timestamp=TIMESTAMP)


def test_entity_get_mapper_converts_every_field(event):
    result = entity_get_mapper(event)

    assert result == GetResponse(
        id=EVENT_ID,
        type=EventType.LOGIN_FAILED,
        timestamp=TIMESTAMP,
        user="astriddominguez",
        source_ip=IPv4Address("192.168.1.10"),
        country="ES",
        details=DETAILS,
    )


def test_entity_get_mapper_without_optional_fields(event):
    event.source_ip = None
    event.country = None
    event.details = {}

    result = entity_get_mapper(event)

    assert result.source_ip is None
    assert result.country is None
    assert result.details == {}


# -------------------------
# Query params -> pagination
# -------------------------


def test_get_all_entity_mapper_converts_pagination():
    result = get_all_entity_mapper(
        filter_params(sort_order=SortOrder.ASC, page=3, limit=50)
    )

    assert result == Pagination(page=3, per_page=50, sort_order=SortOrder.ASC)
    # sort_order is compare=False in Pagination: check it on its own.
    assert result.sort_order is SortOrder.ASC
    assert result.offset == 100


def test_get_all_entity_mapper_defaults():
    result = get_all_entity_mapper(filter_params())

    assert result.page == 1
    assert result.per_page == 20
    assert result.sort_order is SortOrder.DESC


# -------------------------
# Entity list -> GetAllResponse
# -------------------------


def test_entities_get_all_mapper_converts_every_event(event):
    result = entities_get_all_mapper(
        EventList(items=[event, event], total=2), Pagination()
    )

    assert isinstance(result, GetAllResponse)
    assert result.events == [entity_get_mapper(event)] * 2


@pytest.mark.parametrize(
    ("total", "page", "per_page", "total_pages", "has_next", "has_prev"),
    [
        (0, 1, 20, 0, False, False),  # no results
        (5, 1, 20, 1, False, False),  # a single page
        (20, 1, 20, 1, False, False),  # exactly one full page
        (21, 1, 20, 2, True, False),  # first of two pages
        (41, 2, 20, 3, True, True),  # a middle page
        (41, 3, 20, 3, False, True),  # the last page
    ],
)
def test_entities_get_all_mapper_pagination_meta(
    total, page, per_page, total_pages, has_next, has_prev
):
    result = entities_get_all_mapper(
        EventList(items=[], total=total), Pagination(page=page, per_page=per_page)
    )

    meta = result.pagination
    assert meta.total == total
    assert meta.page == page
    assert meta.limit == per_page
    assert meta.total_pages == total_pages
    assert meta.has_next is has_next
    assert meta.has_prev is has_prev
