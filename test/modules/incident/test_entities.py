from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.modules.incident.domain.entities import (
    DESCRIPTION_MAX_LENGTH,
    TITLE_MAX_LENGTH,
    TITLE_MIN_LENGTH,
    Incident,
    IncidentList,
)
from app.modules.incident.domain.enums import IncidentStatus
from app.modules.shared.domain.entities import DomainErrors

# -------------------------
# Fixtures
# -------------------------


@pytest.fixture
def incident_data():
    # pytest creates a new dict for every test, so tests can modify it freely.
    return {
        "id": uuid4(),
        "title": "Brute force against jdoe",
        "description": "Several failed logins followed by a success.",
        "status": IncidentStatus.OPEN,
        "created_by": uuid4(),
        "created_at": datetime.now(UTC),
        "updated_at": datetime.now(UTC),
    }


# -------------------------
# Creation
# -------------------------


def test_create_valid_incident(incident_data):
    incident = Incident(**incident_data)

    assert incident.title == incident_data["title"]
    assert incident.description == incident_data["description"]
    assert incident.status is IncidentStatus.OPEN
    assert incident.created_by == incident_data["created_by"]


def test_create_incident_with_defaults():
    created_by = uuid4()

    incident = Incident(title="Brute force", created_by=created_by)

    assert incident.id is None
    assert incident.description is None
    assert incident.status is IncidentStatus.OPEN
    assert incident.is_active is True


def test_title_and_description_are_stripped(incident_data):
    incident_data["title"] = "  Brute force  "
    incident_data["description"] = "  Details  "

    incident = Incident(**incident_data)

    assert incident.title == "Brute force"
    assert incident.description == "Details"


@pytest.mark.parametrize("description", ["", "   ", None])
def test_empty_description_becomes_none(incident_data, description):
    incident_data["description"] = description

    incident = Incident(**incident_data)

    assert incident.description is None


# -------------------------
# Validation
# -------------------------


@pytest.mark.parametrize(
    "title",
    ["a" * TITLE_MIN_LENGTH, "a" * TITLE_MAX_LENGTH],
    ids=["min", "max"],
)
def test_title_limits_are_accepted(incident_data, title):
    incident_data["title"] = title

    assert Incident(**incident_data).title == title


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("", f"Title must be at least {TITLE_MIN_LENGTH} characters long."),
        ("  ab  ", f"Title must be at least {TITLE_MIN_LENGTH} characters long."),
        (
            "a" * (TITLE_MAX_LENGTH + 1),
            f"Title must not exceed {TITLE_MAX_LENGTH} characters.",
        ),
    ],
    ids=["empty", "too_short_after_strip", "too_long"],
)
def test_invalid_title(incident_data, title, expected):
    incident_data["title"] = title

    with pytest.raises(DomainErrors) as exc_info:
        Incident(**incident_data)

    assert exc_info.value.errors == [expected]


def test_description_max_length_is_accepted(incident_data):
    incident_data["description"] = "a" * DESCRIPTION_MAX_LENGTH

    description = Incident(**incident_data).description

    assert description is not None
    assert len(description) == DESCRIPTION_MAX_LENGTH


def test_description_too_long(incident_data):
    incident_data["description"] = "a" * (DESCRIPTION_MAX_LENGTH + 1)

    with pytest.raises(DomainErrors) as exc_info:
        Incident(**incident_data)

    assert exc_info.value.errors == [
        f"Description must not exceed {DESCRIPTION_MAX_LENGTH} characters."
    ]


@pytest.mark.parametrize("status", ["open", "closed", None])
def test_status_must_be_an_enum(incident_data, status):
    # Dataclasses don't convert types: a plain string must be rejected
    incident_data["status"] = status

    with pytest.raises(DomainErrors) as exc_info:
        Incident(**incident_data)

    assert exc_info.value.errors == ["Status must be a valid incident status."]


@pytest.mark.parametrize("created_by", [None, 1234, "", str(uuid4())])
def test_created_by_must_be_a_uuid(incident_data, created_by):
    incident_data["created_by"] = created_by

    with pytest.raises(DomainErrors) as exc_info:
        Incident(**incident_data)

    assert exc_info.value.errors == ["Created by must be a valid UUID."]


@pytest.mark.parametrize(
    ("field", "expected"),
    [
        ("created_at", "Created at must contain a time zone."),
        ("updated_at", "Updated at must contain a time zone."),
    ],
)
def test_dates_must_have_a_time_zone(incident_data, field, expected):
    incident_data[field] = datetime.now()

    with pytest.raises(DomainErrors) as exc_info:
        Incident(**incident_data)

    assert exc_info.value.errors == [expected]


def test_all_errors_are_reported_together(incident_data):
    incident_data["title"] = ""
    incident_data["created_by"] = None

    with pytest.raises(DomainErrors) as exc_info:
        Incident(**incident_data)

    assert len(exc_info.value.errors) == 2


# -------------------------
# IncidentList
# -------------------------


def test_incident_list_defaults():
    incident_list = IncidentList()

    assert incident_list.items == []
    assert incident_list.total == 0
