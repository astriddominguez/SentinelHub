from dataclasses import FrozenInstanceError
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.modules.audit.domain.entities import (
    ENTITY_ID_MAX_LENGTH,
    AuditLog,
    AuditLogList,
)
from app.modules.audit.domain.enums import AuditAction, AuditEntity
from app.modules.shared.domain.entities import DomainErrors

# -------------------------
# Fixtures
# -------------------------


@pytest.fixture
def auditlog_data():
    # pytest creates a new dict for every test, so tests can modify it freely.
    return {
        "id": uuid4(),
        "user_id": uuid4(),
        "action": AuditAction.ALERT_STATUS_CHANGED,
        "entity": AuditEntity.ALERT,
        "entity_id": str(uuid4()),
        "old_value": {"status": "new"},
        "new_value": {"status": "in_review"},
        "created_at": datetime.now(UTC),
    }


# -------------------------
# Creation
# -------------------------


def test_auditlog_created_correctly(auditlog_data):
    auditlog = AuditLog(**auditlog_data)

    assert auditlog.id == auditlog_data["id"]
    assert auditlog.user_id == auditlog_data["user_id"]
    assert auditlog.action == auditlog_data["action"]
    assert auditlog.entity == auditlog_data["entity"]
    assert auditlog.entity_id == auditlog_data["entity_id"]
    assert auditlog.old_value == auditlog_data["old_value"]
    assert auditlog.new_value == auditlog_data["new_value"]
    assert auditlog.created_at == auditlog_data["created_at"]


def test_auditlog_defaults():
    # id and created_at are filled by PostgreSQL, so they start as None.
    auditlog = AuditLog(
        action=AuditAction.ALERT_ASSIGNED,
        entity=AuditEntity.ALERT,
        entity_id="1234",
    )

    assert auditlog.id is None
    assert auditlog.user_id is None
    assert auditlog.old_value is None
    assert auditlog.new_value is None
    assert auditlog.created_at is None


@pytest.mark.parametrize("field", ["action", "entity", "entity_id"])
def test_auditlog_rejects_missing_required_fields(auditlog_data, field):
    auditlog_data.pop(field)

    with pytest.raises(TypeError):
        AuditLog(**auditlog_data)


# -------------------------
# Immutability
# -------------------------


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("user_id", uuid4()),
        ("action", AuditAction.INCIDENT_CREATED),
        ("entity", AuditEntity.INCIDENT),
        ("entity_id", "other"),
        ("old_value", None),
        ("new_value", None),
    ],
)
def test_auditlog_cannot_be_modified(auditlog_data, field, value):
    auditlog = AuditLog(**auditlog_data)

    with pytest.raises(FrozenInstanceError):
        setattr(auditlog, field, value)


# -------------------------
# User ID
# -------------------------


@pytest.mark.parametrize("user_id", [None, uuid4()])
def test_auditlog_accepts_valid_user_id(auditlog_data, user_id):
    auditlog_data["user_id"] = user_id

    auditlog = AuditLog(**auditlog_data)

    assert auditlog.user_id == user_id


@pytest.mark.parametrize("user_id", [str(uuid4()), "not-a-uuid", 123])
def test_auditlog_rejects_invalid_user_id(auditlog_data, user_id):
    auditlog_data["user_id"] = user_id

    with pytest.raises(DomainErrors) as exc:
        AuditLog(**auditlog_data)

    assert exc.value.errors == ["User ID must be a valid UUID."]


# -------------------------
# Action
# -------------------------


@pytest.mark.parametrize("action", list(AuditAction))
def test_auditlog_accepts_every_action(auditlog_data, action):
    auditlog_data["action"] = action

    auditlog = AuditLog(**auditlog_data)

    assert auditlog.action == action


@pytest.mark.parametrize("action", ["alert.status_changed", "alert.deleted", None])
def test_auditlog_rejects_action_that_is_not_an_enum(auditlog_data, action):
    # Even a string with a valid value is rejected: it must be an AuditAction.
    auditlog_data["action"] = action

    with pytest.raises(DomainErrors) as exc:
        AuditLog(**auditlog_data)

    assert exc.value.errors == ["Action must be a valid audit action."]


# -------------------------
# Entity
# -------------------------


@pytest.mark.parametrize("entity", list(AuditEntity))
def test_auditlog_accepts_every_entity(auditlog_data, entity):
    auditlog_data["entity"] = entity

    auditlog = AuditLog(**auditlog_data)

    assert auditlog.entity == entity


@pytest.mark.parametrize("entity", ["alert", "user", None])
def test_auditlog_rejects_entity_that_is_not_an_enum(auditlog_data, entity):
    auditlog_data["entity"] = entity

    with pytest.raises(DomainErrors) as exc:
        AuditLog(**auditlog_data)

    assert exc.value.errors == ["Entity must be a valid audit entity."]


# -------------------------
# Entity ID
# -------------------------


@pytest.mark.parametrize("entity_id", ["1", "a" * ENTITY_ID_MAX_LENGTH])
def test_auditlog_accepts_valid_entity_id(auditlog_data, entity_id):
    auditlog_data["entity_id"] = entity_id

    auditlog = AuditLog(**auditlog_data)

    assert auditlog.entity_id == entity_id


@pytest.mark.parametrize("entity_id", ["", "   "])
def test_auditlog_rejects_empty_entity_id(auditlog_data, entity_id):
    auditlog_data["entity_id"] = entity_id

    with pytest.raises(DomainErrors) as exc:
        AuditLog(**auditlog_data)

    assert exc.value.errors == ["Entity ID can't be empty."]


def test_auditlog_rejects_too_long_entity_id(auditlog_data):
    auditlog_data["entity_id"] = "a" * (ENTITY_ID_MAX_LENGTH + 1)

    with pytest.raises(DomainErrors) as exc:
        AuditLog(**auditlog_data)

    assert exc.value.errors == [
        f"Entity ID must not exceed {ENTITY_ID_MAX_LENGTH} characters."
    ]


# -------------------------
# Old Value & New Value
# -------------------------


@pytest.mark.parametrize(
    "value",
    [None, "new", 3, ["a", "b"], {"status": "new", "assigned_to": None}],
)
def test_auditlog_accepts_any_old_and_new_value(auditlog_data, value):
    auditlog_data["old_value"] = value
    auditlog_data["new_value"] = value

    auditlog = AuditLog(**auditlog_data)

    assert auditlog.old_value == value
    assert auditlog.new_value == value


# -------------------------
# Created At
# -------------------------


def test_auditlog_rejects_naive_created_at(auditlog_data):
    auditlog_data["created_at"] = datetime.now()

    with pytest.raises(DomainErrors) as exc:
        AuditLog(**auditlog_data)

    assert exc.value.errors == ["Created at must contain a time zone."]


# -------------------------
# Several errors at once
# -------------------------


def test_auditlog_collects_all_errors(auditlog_data):
    auditlog_data["user_id"] = "not-a-uuid"
    auditlog_data["action"] = "alert.deleted"
    auditlog_data["entity"] = "user"
    auditlog_data["entity_id"] = ""
    auditlog_data["created_at"] = datetime.now()

    with pytest.raises(DomainErrors) as exc:
        AuditLog(**auditlog_data)

    assert exc.value.errors == [
        "Action must be a valid audit action.",
        "Entity must be a valid audit entity.",
        "Entity ID can't be empty.",
        "User ID must be a valid UUID.",
        "Created at must contain a time zone.",
    ]


# -------------------------
# AuditLogList
# -------------------------


def test_auditlog_list_defaults():
    auditlog_list = AuditLogList()

    assert auditlog_list.items == []
    assert auditlog_list.total == 0


def test_auditlog_list_rejects_negative_total():
    with pytest.raises(DomainErrors):
        AuditLogList(total=-1)
