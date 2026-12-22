import pytest

from app.modules.alert.domain.enums import AlertSeverity
from app.modules.detection.domain.rules.unusual_access import UnusualAccessRule
from app.modules.events.domain.enums import EventType
from test.modules.detection.helpers import USER, make_context

# -------------------------
# UnusualAccessRule
# -------------------------


def test_unusual_access_fires_from_another_country():
    context = make_context(EventType.LOGIN_SUCCESS, country="FR", usual_country="ES")

    detection = UnusualAccessRule().evaluate(context)

    assert detection is not None
    assert detection.rule == "unusual_access"
    assert detection.severity == AlertSeverity.MEDIUM
    assert detection.subject == USER
    assert detection.event_ids == (context.event.id,)


def test_unusual_access_does_not_fire_from_the_usual_country():
    context = make_context(EventType.LOGIN_SUCCESS, country="ES", usual_country="ES")

    assert UnusualAccessRule().evaluate(context) is None


def test_unusual_access_does_not_fire_without_usual_country():
    # A new user has no usual country yet: their first login is not an alert
    context = make_context(EventType.LOGIN_SUCCESS, country="FR", usual_country=None)

    assert UnusualAccessRule().evaluate(context) is None


def test_unusual_access_does_not_fire_when_the_event_has_no_country():
    context = make_context(EventType.LOGIN_SUCCESS, country=None, usual_country="ES")

    assert UnusualAccessRule().evaluate(context) is None


@pytest.mark.parametrize(
    ("country", "usual_country"), [("ES", "es"), ("es", "ES"), ("es", "es")]
)
def test_unusual_access_ignores_letter_case(country, usual_country):
    # Same country written in different case is not an unusual access
    context = make_context(
        EventType.LOGIN_SUCCESS, country=country, usual_country=usual_country
    )

    assert UnusualAccessRule().evaluate(context) is None


@pytest.mark.parametrize(
    "event_type",
    [t for t in EventType if t != EventType.LOGIN_SUCCESS],
)
def test_unusual_access_ignores_other_event_types(event_type):
    # Even from another country: only login_success counts
    context = make_context(event_type, country="FR", usual_country="ES")

    assert UnusualAccessRule().evaluate(context) is None
