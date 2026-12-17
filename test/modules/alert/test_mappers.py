from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest

from app.modules.alert.application.mappers import (
    entity_model_mapper,
    model_entity_mapper,
)
from app.modules.alert.domain.entities import Alert
from app.modules.alert.domain.enums import AlertSeverity, AlertStatus
from app.modules.alert.infrastructure.models import AlertModel

EVENT_IDS = [
    UUID("11111111-1111-1111-1111-111111111111"),
    UUID("22222222-2222-2222-2222-222222222222"),
]

# -------------------------
# Fixtures
# -------------------------


@pytest.fixture
def model() -> AlertModel:
    # Every field has a value, so a field the mapper forgets makes a test fail
    return AlertModel(
        id=uuid4(),
        rule="brute_force",
        severity=AlertSeverity.HIGH,
        status=AlertStatus.IN_REVIEW,
        subject="192.168.1.100",
        event_ids=list(EVENT_IDS),
        assigned_to=uuid4(),
        incident_id=uuid4(),
        is_active=True,
        created_at=datetime(2026, 12, 1, 10, 0, tzinfo=UTC),
        updated_at=datetime(2026, 12, 2, 10, 0, tzinfo=UTC),
    )


@pytest.fixture
def alert() -> Alert:
    return Alert(
        id=uuid4(),
        rule="brute_force",
        severity=AlertSeverity.HIGH,
        status=AlertStatus.IN_REVIEW,
        subject="192.168.1.100",
        event_ids=list(EVENT_IDS),
        assigned_to=uuid4(),
        incident_id=uuid4(),
        created_at=datetime(2026, 12, 1, 10, 0, tzinfo=UTC),
        updated_at=datetime(2026, 12, 2, 10, 0, tzinfo=UTC),
    )


# -------------------------
# AlertModel -> Alert
# -------------------------


def test_model_entity_mapper_converts_every_field(model):
    result = model_entity_mapper(model)

    assert isinstance(result, Alert)
    assert result.id == model.id
    assert result.rule == model.rule
    assert result.severity == model.severity
    assert result.status == model.status
    assert result.subject == model.subject
    assert result.event_ids == EVENT_IDS
    assert result.assigned_to == model.assigned_to
    assert result.incident_id == model.incident_id
    assert result.is_active is True
    # Alert compares without dates (compare=False): check them one by one
    assert result.created_at == model.created_at
    assert result.updated_at == model.updated_at


def test_model_entity_mapper_keeps_inactive_alerts(model):
    model.is_active = False

    assert model_entity_mapper(model).is_active is False


def test_model_entity_mapper_accepts_alert_without_references(model):
    model.assigned_to = None
    model.incident_id = None
    model.event_ids = []

    result = model_entity_mapper(model)

    assert result.assigned_to is None
    assert result.incident_id is None
    assert result.event_ids == []


# -------------------------
# Alert -> AlertModel
# -------------------------


def test_entity_model_mapper_converts_every_field(alert):
    result = entity_model_mapper(alert)

    assert isinstance(result, AlertModel)
    assert result.id == alert.id
    assert result.rule == alert.rule
    assert result.severity == alert.severity
    assert result.status == alert.status
    assert result.subject == alert.subject
    assert result.event_ids == EVENT_IDS
    assert result.assigned_to == alert.assigned_to
    assert result.incident_id == alert.incident_id
    assert result.is_active is True
    assert result.created_at == alert.created_at
    assert result.updated_at == alert.updated_at


def test_entity_model_mapper_keeps_inactive_alerts(alert):
    alert.deactivate()

    assert entity_model_mapper(alert).is_active is False


def test_entity_model_mapper_leaves_database_fields_empty_for_new_alerts():
    # PostgreSQL fills id, created_at and updated_at when the alert is saved
    alert = Alert(rule="brute_force", severity=AlertSeverity.HIGH, subject="jdoe")

    result = entity_model_mapper(alert)

    assert result.id is None
    assert result.created_at is None
    assert result.updated_at is None
    assert result.status == AlertStatus.NEW


# -------------------------
# Round trip
# -------------------------


def test_round_trip_keeps_the_alert(alert):
    result = model_entity_mapper(entity_model_mapper(alert))

    assert result == alert
    assert result.created_at == alert.created_at
    assert result.updated_at == alert.updated_at
