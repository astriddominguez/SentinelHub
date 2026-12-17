import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.exc import DataError, IntegrityError, StatementError

from app.modules.alert.domain.enums import AlertSeverity, AlertStatus
from app.modules.alert.infrastructure.models import AlertModel

# --------------------------------------------------
# CREATION
# --------------------------------------------------


def test_create_alert(db_session):
    alert = AlertModel(
        rule="Suspicious login detected",
        subject="192.168.1.10",
    )

    db_session.add(alert)
    db_session.flush()

    assert isinstance(alert.id, uuid.UUID)
    assert alert.rule == "Suspicious login detected"
    assert alert.subject == "192.168.1.10"
    assert alert.severity == AlertSeverity.LOW
    assert alert.status == AlertStatus.NEW
    assert alert.event_ids == []
    assert alert.assigned_to is None
    assert alert.incident_id is None
    assert alert.created_at is not None
    assert alert.updated_at is not None


# --------------------------------------------------
# RULE VALIDATION
# --------------------------------------------------


@pytest.mark.parametrize(
    "rule",
    [
        "abc",  # Too short
        "a",  # Too short
        "",  # Empty
    ],
)
def test_alert_rule_too_short(db_session, rule):
    alert = AlertModel(
        rule=rule,
        subject="192.168.1.10",
    )

    db_session.add(alert)

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_alert_rule_max_length(db_session):
    alert = AlertModel(
        rule="a" * 256,
        subject="192.168.1.10",
    )

    db_session.add(alert)

    with pytest.raises(DataError):
        db_session.flush()


def test_alert_rule_max_length_valid(db_session):
    alert = AlertModel(
        rule="a" * 255,
        subject="192.168.1.10",
    )

    db_session.add(alert)
    db_session.flush()

    assert len(alert.rule) == 255


# --------------------------------------------------
# SUBJECT VALIDATION
# --------------------------------------------------


def test_alert_subject_required(db_session):
    alert = AlertModel(
        rule="Suspicious login",
        subject=None,
    )

    db_session.add(alert)

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_alert_subject_empty(db_session):
    alert = AlertModel(
        rule="Suspicious login",
        subject="",
    )

    db_session.add(alert)

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_alert_subject_max_length(db_session):
    alert = AlertModel(
        rule="Suspicious login",
        subject="a" * 256,
    )

    db_session.add(alert)

    with pytest.raises(DataError):
        db_session.flush()


def test_alert_subject_max_length_valid(db_session):
    alert = AlertModel(
        rule="Suspicious login",
        subject="a" * 255,
    )

    db_session.add(alert)
    db_session.flush()

    assert len(alert.subject) == 255


# --------------------------------------------------
# SEVERITY ENUM
# --------------------------------------------------


@pytest.mark.parametrize(
    "severity",
    [
        AlertSeverity.LOW,
        AlertSeverity.MEDIUM,
        AlertSeverity.HIGH,
        AlertSeverity.CRITICAL,
    ],
)
def test_alert_valid_severity(db_session, severity):
    alert = AlertModel(
        rule="Suspicious login",
        subject="192.168.1.10",
        severity=severity,
    )

    db_session.add(alert)
    db_session.flush()

    assert alert.severity == severity


def test_alert_default_severity(db_session):
    alert = AlertModel(
        rule="Suspicious login",
        subject="192.168.1.10",
    )

    db_session.add(alert)
    db_session.flush()

    assert alert.severity == AlertSeverity.LOW


def test_alert_invalid_severity(db_session):
    alert = AlertModel(
        rule="Suspicious login",
        subject="192.168.1.10",
        severity="UNKNOWN",
    )

    db_session.add(alert)

    with pytest.raises((LookupError, StatementError)):
        db_session.flush()


# --------------------------------------------------
# STATUS ENUM
# --------------------------------------------------


@pytest.mark.parametrize(
    "status",
    [
        AlertStatus.NEW,
        AlertStatus.IN_REVIEW,
        AlertStatus.RESOLVED,
        AlertStatus.FALSE_POSITIVE,
    ],
)
def test_alert_valid_status(db_session, status):
    alert = AlertModel(
        rule="Suspicious login",
        subject="192.168.1.10",
        status=status,
    )

    db_session.add(alert)
    db_session.flush()

    assert alert.status == status


def test_alert_default_status(db_session):
    alert = AlertModel(
        rule="Suspicious login",
        subject="192.168.1.10",
    )

    db_session.add(alert)
    db_session.flush()

    assert alert.status == AlertStatus.NEW


def test_alert_invalid_status(db_session):
    alert = AlertModel(
        rule="Suspicious login",
        subject="192.168.1.10",
        status="UNKNOWN",
    )

    db_session.add(alert)

    with pytest.raises((LookupError, StatementError)):
        db_session.flush()


# --------------------------------------------------
# EVENT IDS
# --------------------------------------------------


def test_alert_event_ids_default_empty(db_session):
    alert = AlertModel(
        rule="Suspicious login",
        subject="192.168.1.10",
    )

    db_session.add(alert)
    db_session.flush()

    assert alert.event_ids == []


def test_alert_event_ids_can_be_saved(db_session):
    event_ids = [uuid.uuid4(), uuid.uuid4()]

    alert = AlertModel(
        rule="Suspicious login",
        subject="192.168.1.10",
        event_ids=event_ids,
    )

    db_session.add(alert)
    db_session.flush()
    # Reload from PostgreSQL: checks what was stored, not the list passed in
    db_session.refresh(alert)

    assert alert.event_ids == event_ids


def test_alert_event_ids_reject_non_uuid_values(db_session):
    # Old MongoDB ObjectId format: events use UUIDs as their id
    alert = AlertModel(
        rule="Suspicious login",
        subject="192.168.1.10",
        event_ids=["507f1f77bcf86cd799439011"],
    )

    db_session.add(alert)

    with pytest.raises((DataError, StatementError)):
        db_session.flush()


# --------------------------------------------------
# FOREIGN KEYS
# --------------------------------------------------


def test_alert_assigned_to_nullable(db_session):
    alert = AlertModel(
        rule="Suspicious login",
        subject="192.168.1.10",
        assigned_to=None,
    )

    db_session.add(alert)
    db_session.flush()

    assert alert.assigned_to is None


def test_alert_incident_id_nullable(db_session):
    alert = AlertModel(
        rule="Suspicious login",
        subject="192.168.1.10",
        incident_id=None,
    )

    db_session.add(alert)
    db_session.flush()

    assert alert.incident_id is None


# --------------------------------------------------
# UUID
# --------------------------------------------------


def test_alert_has_unique_id(db_session):
    alert1 = AlertModel(
        rule="Suspicious login",
        subject="192.168.1.10",
    )

    alert2 = AlertModel(
        rule="Malware detected",
        subject="192.168.1.20",
    )

    db_session.add_all([alert1, alert2])
    db_session.flush()

    assert alert1.id != alert2.id


# --------------------------------------------------
# DATABASE QUERIES
# --------------------------------------------------


def test_alert_can_be_retrieved_by_id(db_session):
    alert = AlertModel(
        rule="Suspicious login",
        subject="192.168.1.10",
    )

    db_session.add(alert)
    db_session.flush()

    result = db_session.execute(
        select(AlertModel).where(AlertModel.id == alert.id)
    ).scalar_one()

    assert result.id == alert.id


# --------------------------------------------------
# REPRESENTATION
# --------------------------------------------------


def test_alert_repr(db_session):
    alert = AlertModel(
        rule="Suspicious login",
        subject="192.168.1.10",
    )

    db_session.add(alert)
    db_session.flush()

    representation = repr(alert)

    assert "Suspicious login" in representation
    assert "low" in representation
    assert "new" in representation
