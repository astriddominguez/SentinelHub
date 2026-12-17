from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.modules.alert.domain.entities import (
    RULE_MIN_LENGTH,
    TEXT_MAX_LENGTH,
    Alert,
    AlertList,
)
from app.modules.alert.domain.enums import AlertSeverity, AlertStatus
from app.modules.shared.domain.entities import DomainErrors

# -------------------------
# Fixtures
# -------------------------


@pytest.fixture
def alert_data():
    # pytest creates a new dict for every test, so tests can modify it freely.
    return {
        "id": uuid4(),
        "rule": "brute_force",
        "severity": AlertSeverity.HIGH,
        "status": AlertStatus.IN_REVIEW,
        "subject": "192.168.1.120",
        "event_ids": [uuid4(), uuid4()],
        "assigned_to": uuid4(),
        "incident_id": uuid4(),
        "created_at": datetime.now(UTC),
        "updated_at": datetime.now(UTC),
    }


# -------------------------
# Creation
# -------------------------


def test_alert_created_correctly(alert_data):
    alert = Alert(**alert_data)

    assert alert.id == alert_data["id"]
    assert alert.rule == alert_data["rule"]
    assert alert.severity == alert_data["severity"]
    assert alert.status == alert_data["status"]
    assert alert.subject == alert_data["subject"]
    assert alert.event_ids == alert_data["event_ids"]
    assert alert.assigned_to == alert_data["assigned_to"]
    assert alert.incident_id == alert_data["incident_id"]
    assert alert.created_at == alert_data["created_at"]
    assert alert.updated_at == alert_data["updated_at"]


def test_alert_defaults():
    alert = Alert(rule="brute_force", severity=AlertSeverity.LOW, subject="jdoe")

    # id, created_at and updated_at are filled by PostgreSQL when it is saved
    assert alert.id is None
    assert alert.created_at is None
    assert alert.updated_at is None
    assert alert.is_active is True
    assert alert.status == AlertStatus.NEW
    assert alert.event_ids == []
    assert alert.assigned_to is None
    assert alert.incident_id is None


def test_alert_event_ids_default_is_not_shared():
    first = Alert(rule="brute_force", severity=AlertSeverity.LOW, subject="jdoe")
    second = Alert(rule="brute_force", severity=AlertSeverity.LOW, subject="jdoe")

    first.event_ids.append(uuid4())

    assert second.event_ids == []


@pytest.mark.parametrize("field", ["rule", "severity", "subject"])
def test_alert_rejects_missing_required_fields(alert_data, field):
    alert_data.pop(field)

    with pytest.raises(TypeError):
        Alert(**alert_data)


# -------------------------
# Rule
# -------------------------


def test_alert_strips_rule(alert_data):
    alert_data["rule"] = "  brute_force  "

    assert Alert(**alert_data).rule == "brute_force"


@pytest.mark.parametrize("rule", ["", "     ", "a" * (RULE_MIN_LENGTH - 1)])
def test_alert_rejects_too_short_rule(alert_data, rule):
    alert_data["rule"] = rule

    with pytest.raises(DomainErrors) as exc:
        Alert(**alert_data)

    assert exc.value.errors == [
        f"Rule must be at least {RULE_MIN_LENGTH} characters long."
    ]


def test_alert_rejects_too_long_rule(alert_data):
    alert_data["rule"] = "a" * (TEXT_MAX_LENGTH + 1)

    with pytest.raises(DomainErrors) as exc:
        Alert(**alert_data)

    assert exc.value.errors == [f"Rule must not exceed {TEXT_MAX_LENGTH} characters."]


@pytest.mark.parametrize("length", [RULE_MIN_LENGTH, TEXT_MAX_LENGTH])
def test_alert_accepts_rule_length_limits(alert_data, length):
    alert_data["rule"] = "a" * length

    assert len(Alert(**alert_data).rule) == length


# -------------------------
# Subject
# -------------------------


def test_alert_strips_subject(alert_data):
    alert_data["subject"] = "  jdoe  "

    assert Alert(**alert_data).subject == "jdoe"


@pytest.mark.parametrize("subject", ["", "   "])
def test_alert_rejects_empty_subject(alert_data, subject):
    alert_data["subject"] = subject

    with pytest.raises(DomainErrors) as exc:
        Alert(**alert_data)

    assert exc.value.errors == ["Subject can't be empty."]


def test_alert_rejects_too_long_subject(alert_data):
    alert_data["subject"] = "a" * (TEXT_MAX_LENGTH + 1)

    with pytest.raises(DomainErrors) as exc:
        Alert(**alert_data)

    assert exc.value.errors == [
        f"Subject must not exceed {TEXT_MAX_LENGTH} characters."
    ]


# -------------------------
# Event IDs
# -------------------------


def test_alert_rejects_event_ids_that_are_not_uuids(alert_data):
    alert_data["event_ids"] = [uuid4(), "not-a-uuid"]

    with pytest.raises(DomainErrors) as exc:
        Alert(**alert_data)

    assert exc.value.errors == ["Event IDs must be valid UUIDs."]


def test_alert_rejects_duplicated_event_ids(alert_data):
    event_id = uuid4()
    alert_data["event_ids"] = [event_id, event_id]

    with pytest.raises(DomainErrors) as exc:
        Alert(**alert_data)

    assert exc.value.errors == ["Event IDs can't contain duplicates."]


# -------------------------
# References and dates
# -------------------------


@pytest.mark.parametrize(
    ("field", "message"),
    [
        ("assigned_to", "Assigned to must be a valid UUID."),
        ("incident_id", "Incident ID must be a valid UUID."),
    ],
)
def test_alert_rejects_references_that_are_not_uuids(alert_data, field, message):
    alert_data[field] = 5

    with pytest.raises(DomainErrors) as exc:
        Alert(**alert_data)

    assert exc.value.errors == [message]


@pytest.mark.parametrize(
    ("field", "message"),
    [
        ("created_at", "Created at must contain a time zone."),
        ("updated_at", "Updated at must contain a time zone."),
    ],
)
def test_alert_rejects_dates_without_time_zone(alert_data, field, message):
    alert_data[field] = datetime.now()

    with pytest.raises(DomainErrors) as exc:
        Alert(**alert_data)

    assert exc.value.errors == [message]


# -------------------------
# Several errors at once
# -------------------------


def test_alert_collects_all_errors(alert_data):
    alert_data["rule"] = ""
    alert_data["subject"] = " "
    alert_data["event_ids"] = ["not-a-uuid"]
    alert_data["created_at"] = datetime.now()

    with pytest.raises(DomainErrors) as exc:
        Alert(**alert_data)

    assert exc.value.errors == [
        f"Rule must be at least {RULE_MIN_LENGTH} characters long.",
        "Subject can't be empty.",
        "Event IDs must be valid UUIDs.",
        "Created at must contain a time zone.",
    ]


# -------------------------
# AlertList
# -------------------------


def test_alert_list_defaults():
    alert_list = AlertList()

    assert alert_list.items == []
    assert alert_list.total == 0


def test_alert_list_rejects_negative_total():
    with pytest.raises(DomainErrors):
        AlertList(total=-1)
