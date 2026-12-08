from datetime import UTC, datetime
from ipaddress import IPv4Address, IPv6Address
from uuid import UUID, uuid4

import pytest

from app.modules.events.domain.entities import Event
from app.modules.events.domain.enums import EventType
from app.modules.shared.domain.entities import DomainErrors

# -------------------------
# Fixtures
# -------------------------


@pytest.fixture
def event_data():
    # pytest creates a new dict for every test, so tests can modify it freely.
    return {
        "id": uuid4(),
        "type": EventType.LOGIN_FAILED,
        "timestamp": datetime.now(UTC),
        "user": "astriddominguez",
        "source_ip": IPv4Address("192.168.1.10"),
        "country": "ES",
        "details": {"reason": "wrong_password", "user_agent": "..."},
    }


# -------------------------
# Creation
# -------------------------


def test_event_created_correctly(event_data):
    event = Event(**event_data)

    assert event.id == event_data["id"]
    assert event.type == EventType.LOGIN_FAILED
    assert event.timestamp == event_data["timestamp"]
    assert event.user == "astriddominguez"
    assert event.source_ip == IPv4Address("192.168.1.10")
    assert event.country == "ES"
    assert event.details == {"reason": "wrong_password", "user_agent": "..."}


def test_event_defaults():
    event = Event(type=EventType.LOGIN_FAILED, user="astriddominguez")

    assert isinstance(event.id, UUID)
    assert event.timestamp.tzinfo is not None
    assert event.source_ip is None
    assert event.country is None
    assert event.details == {}


def test_event_ids_are_unique():
    first = Event(type=EventType.LOGIN_FAILED, user="a")
    second = Event(type=EventType.LOGIN_FAILED, user="b")

    assert first.id != second.id


def test_details_not_shared_between_events():
    first = Event(type=EventType.LOGIN_FAILED, user="a")
    second = Event(type=EventType.LOGIN_FAILED, user="b")

    first.details["reason"] = "wrong_password"

    assert second.details == {}


@pytest.mark.parametrize("field", ["user", "type"])
def test_event_rejects_missing_required_fields(event_data, field):
    event_data.pop(field)

    with pytest.raises(TypeError):
        Event(**event_data)


# -------------------------
# Source IP
# -------------------------


@pytest.mark.parametrize(
    ("source_ip", "expected"),
    [
        (IPv4Address("127.0.0.1"), IPv4Address("127.0.0.1")),
        ("127.0.0.1", IPv4Address("127.0.0.1")),
        (IPv6Address("2001:db8::1"), IPv6Address("2001:db8::1")),
        ("2001:db8::1", IPv6Address("2001:db8::1")),
    ],
)
def test_source_ip_is_converted(event_data, source_ip, expected):
    event_data["source_ip"] = source_ip

    event = Event(**event_data)

    assert event.source_ip == expected
    assert type(event.source_ip) is type(expected)


@pytest.mark.parametrize(
    "source_ip", ["invalid_ip", "999.999.999.999", "not-an-address"]
)
def test_rejects_invalid_source_ip(event_data, source_ip):
    event_data["source_ip"] = source_ip

    with pytest.raises(DomainErrors) as exc:
        Event(**event_data)

    assert exc.value.errors == ["Source IP is not a valid address"]


# -------------------------
# Country
# -------------------------


@pytest.mark.parametrize(
    ("country", "expected"),
    [
        ("ES", "ES"),
        ("es", "ES"),
        ("fr", "FR"),
    ],
)
def test_country_is_uppercased(event_data, country, expected):
    event_data["country"] = country

    event = Event(**event_data)

    assert event.country == expected


@pytest.mark.parametrize("country", ["ESP", "E", "12", "ES1", "1A"])
def test_rejects_invalid_country(event_data, country):
    event_data["country"] = country

    with pytest.raises(DomainErrors) as exc:
        Event(**event_data)

    assert exc.value.errors == ["Country must have length 2"]


# -------------------------
# Timestamp
# -------------------------


def test_rejects_naive_timestamp(event_data):
    event_data["timestamp"] = datetime(2026, 1, 1)

    with pytest.raises(DomainErrors) as exc:
        Event(**event_data)

    assert exc.value.errors == ["Timestamp must contain a time zone"]


# -------------------------
# User
# -------------------------


@pytest.mark.parametrize("user", ["", " ", "   ", "\t"])
def test_rejects_empty_user(event_data, user):
    event_data["user"] = user

    with pytest.raises(DomainErrors) as exc:
        Event(**event_data)

    assert exc.value.errors == ["User can't be empty"]


# -------------------------
# Several errors at once
# -------------------------


def test_collects_all_errors(event_data):
    event_data["source_ip"] = "invalid_ip"
    event_data["timestamp"] = datetime(2026, 1, 1)
    event_data["country"] = "ESP"
    event_data["user"] = " "

    with pytest.raises(DomainErrors) as exc:
        Event(**event_data)

    assert exc.value.errors == [
        "Source IP is not a valid address",
        "Timestamp must contain a time zone",
        "Country must have length 2",
        "User can't be empty",
    ]
