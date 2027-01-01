from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.modules.alert.domain.entities import (
    RULE_MIN_LENGTH,
    TEXT_MAX_LENGTH,
    Alert,
    AlertList,
    InvalidAlertAssignment,
    InvalidAlertGrouping,
    InvalidAlertStatusTransition,
)
from app.modules.alert.domain.enums import AlertSeverity, AlertStatus
from app.modules.shared.domain.entities import DomainError, DomainErrors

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


# -------------------------
# Alert.change_status
# -------------------------
# The expected flows are written out here, not read from
# ALERT_STATUS_TRANSITIONS: a test that copied the rules would pass even if the
# rules were wrong.

VALID_TRANSITIONS = [
    (AlertStatus.NEW, AlertStatus.IN_REVIEW),
    (AlertStatus.IN_REVIEW, AlertStatus.RESOLVED),
    (AlertStatus.IN_REVIEW, AlertStatus.FALSE_POSITIVE),
]

INVALID_TRANSITIONS = [
    # Skipping in_review
    (AlertStatus.NEW, AlertStatus.RESOLVED),
    (AlertStatus.NEW, AlertStatus.FALSE_POSITIVE),
    # Going back
    (AlertStatus.IN_REVIEW, AlertStatus.NEW),
    # Leaving a final status
    (AlertStatus.RESOLVED, AlertStatus.NEW),
    (AlertStatus.RESOLVED, AlertStatus.IN_REVIEW),
    (AlertStatus.RESOLVED, AlertStatus.FALSE_POSITIVE),
    (AlertStatus.FALSE_POSITIVE, AlertStatus.NEW),
    (AlertStatus.FALSE_POSITIVE, AlertStatus.IN_REVIEW),
    (AlertStatus.FALSE_POSITIVE, AlertStatus.RESOLVED),
    # Same status: not a change
    (AlertStatus.NEW, AlertStatus.NEW),
    (AlertStatus.IN_REVIEW, AlertStatus.IN_REVIEW),
    (AlertStatus.RESOLVED, AlertStatus.RESOLVED),
    (AlertStatus.FALSE_POSITIVE, AlertStatus.FALSE_POSITIVE),
]


def _ids(transitions: list[tuple[AlertStatus, AlertStatus]]) -> list[str]:
    return [f"{current.value}->{new.value}" for current, new in transitions]


def test_every_status_pair_is_covered():
    # 4 statuses → 16 pairs: each one must be listed as valid or invalid.
    covered = set(VALID_TRANSITIONS) | set(INVALID_TRANSITIONS)
    assert covered == {(a, b) for a in AlertStatus for b in AlertStatus}


@pytest.mark.parametrize(
    ("status", "new_status"), VALID_TRANSITIONS, ids=_ids(VALID_TRANSITIONS)
)
def test_change_status_allows_valid_transitions(alert_data, status, new_status):
    alert_data["status"] = status
    alert = Alert(**alert_data)

    alert.change_status(new_status)

    assert alert.status is new_status


@pytest.mark.parametrize(
    ("status", "new_status"), INVALID_TRANSITIONS, ids=_ids(INVALID_TRANSITIONS)
)
def test_change_status_rejects_invalid_transitions(alert_data, status, new_status):
    alert_data["status"] = status
    alert = Alert(**alert_data)

    with pytest.raises(InvalidAlertStatusTransition) as exc_info:
        alert.change_status(new_status)

    # The alert is left as it was, and the error says what was attempted
    assert alert.status is status
    assert exc_info.value.current is status
    assert exc_info.value.new is new_status


def test_change_status_error_message_is_clear(alert_data):
    alert_data["status"] = AlertStatus.RESOLVED
    alert = Alert(**alert_data)

    with pytest.raises(InvalidAlertStatusTransition) as exc_info:
        alert.change_status(AlertStatus.NEW)

    assert exc_info.value.message == (
        "Alert status can't change from 'resolved' to 'new'."
    )


def test_change_status_full_flow(alert_data):
    alert_data["status"] = AlertStatus.NEW
    alert = Alert(**alert_data)

    alert.change_status(AlertStatus.IN_REVIEW)
    alert.change_status(AlertStatus.RESOLVED)

    assert alert.status is AlertStatus.RESOLVED


def test_invalid_transition_is_a_domain_error():
    # The use case catches DomainError: this one must not escape it as a 500
    assert issubclass(InvalidAlertStatusTransition, DomainError)


# -------------------------
# Alert.assign
# -------------------------
# Whether the user exists and is an analyst is checked by the use case, not by
# the entity: these tests only cover the rules of the alert itself.


@pytest.mark.parametrize("status", [AlertStatus.NEW, AlertStatus.IN_REVIEW])
def test_assign_alert_without_analyst(alert_data, status):
    alert_data["assigned_to"] = None
    alert_data["status"] = status
    alert = Alert(**alert_data)
    analyst_id = uuid4()

    alert.assign(analyst_id=analyst_id)

    assert alert.assigned_to == analyst_id
    # Assigning doesn't change the status
    assert alert.status == status


@pytest.mark.parametrize("status", [AlertStatus.NEW, AlertStatus.IN_REVIEW])
def test_reassign_alert_to_another_analyst(alert_data, status):
    alert_data["status"] = status
    alert = Alert(**alert_data)
    other_analyst_id = uuid4()

    alert.assign(analyst_id=other_analyst_id)

    assert alert.assigned_to == other_analyst_id
    assert alert.status == status


def test_assign_alert_when_already_assigned(alert_data):
    # Assigning the analyst it already has is not a change
    analyst_id = alert_data["assigned_to"]
    alert = Alert(**alert_data)

    with pytest.raises(InvalidAlertAssignment) as exc_info:
        alert.assign(analyst_id=analyst_id)

    assert alert.assigned_to == analyst_id
    assert exc_info.value.message == f"Alert is already assigned to '{analyst_id}'."


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (AlertStatus.FALSE_POSITIVE, "false_positive"),
        (AlertStatus.RESOLVED, "resolved"),
    ],
)
def test_assign_alert_when_status_is_not_open(alert_data, status, expected):
    alert_data["assigned_to"] = None
    alert_data["status"] = status
    alert = Alert(**alert_data)

    with pytest.raises(InvalidAlertAssignment) as exc_info:
        alert.assign(analyst_id=uuid4())

    assert alert.assigned_to is None
    assert exc_info.value.message == (
        f"Alert can't be assigned because it is '{expected}'."
    )


@pytest.mark.parametrize("status", [AlertStatus.FALSE_POSITIVE, AlertStatus.RESOLVED])
def test_closed_alert_keeps_its_analyst_when_assign_fails(alert_data, status):
    # A failed assignment must not erase the analyst the alert already had
    analyst_id = alert_data["assigned_to"]
    alert_data["status"] = status
    alert = Alert(**alert_data)

    with pytest.raises(InvalidAlertAssignment):
        alert.assign(analyst_id=uuid4())

    assert alert.assigned_to == analyst_id


@pytest.mark.parametrize("analyst_id", [None, 1234, "", "1234", str(uuid4())])
def test_assign_alert_with_invalid_assignee_uuid(alert_data, analyst_id):
    # str(uuid4()) is the most likely mistake: a UUID that arrives as text
    alert_data["assigned_to"] = None
    alert = Alert(**alert_data)

    with pytest.raises(DomainErrors) as exc_info:
        alert.assign(analyst_id=analyst_id)

    assert alert.assigned_to is None
    assert exc_info.value.errors == ["Assigned to must be a valid UUID."]


def test_invalid_assignment_is_a_domain_error():
    # The use case catches DomainError: this one must not escape it as a 500
    assert issubclass(InvalidAlertAssignment, DomainError)


# -------------------------
# attach_to_incident
# -------------------------


def test_attach_alert_to_incident(alert_data):
    alert_data["incident_id"] = None
    alert = Alert(**alert_data)
    incident_id = uuid4()

    alert.attach_to_incident(incident_id=incident_id)

    assert alert.incident_id == incident_id


@pytest.mark.parametrize("status", list(AlertStatus))
def test_attach_alert_to_incident_in_any_status(alert_data, status):
    # A closed alert can still be part of the incident it belonged to
    alert_data["incident_id"] = None
    alert_data["status"] = status
    alert = Alert(**alert_data)
    incident_id = uuid4()

    alert.attach_to_incident(incident_id=incident_id)

    assert alert.incident_id == incident_id


@pytest.mark.parametrize("same_incident", [True, False], ids=["same", "other"])
def test_attach_alert_already_in_an_incident(alert_data, same_incident):
    current = alert_data["incident_id"]
    alert = Alert(**alert_data)
    new_incident = current if same_incident else uuid4()

    with pytest.raises(InvalidAlertGrouping) as exc_info:
        alert.attach_to_incident(incident_id=new_incident)

    # The alert keeps the incident it had
    assert alert.incident_id == current
    assert exc_info.value.message == f"Alert already belongs to incident '{current}'."


@pytest.mark.parametrize("incident_id", [None, 1234, "", str(uuid4())])
def test_attach_alert_with_invalid_incident_uuid(alert_data, incident_id):
    alert_data["incident_id"] = None
    alert = Alert(**alert_data)

    with pytest.raises(DomainErrors) as exc_info:
        alert.attach_to_incident(incident_id=incident_id)

    assert alert.incident_id is None
    assert exc_info.value.errors == ["Incident ID must be a valid UUID."]


def test_invalid_grouping_is_a_domain_error():
    # The use case catches DomainError: this one must not escape it as a 500
    assert issubclass(InvalidAlertGrouping, DomainError)
