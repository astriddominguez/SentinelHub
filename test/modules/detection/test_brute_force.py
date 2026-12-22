import pytest

from app.modules.alert.domain.enums import AlertSeverity
from app.modules.detection.domain.rules.brute_force import (
    MAX_FAILED_LOGINS,
    BruteForceRule,
)
from app.modules.events.domain.enums import EventType
from test.modules.detection.helpers import USER, make_context

# -------------------------
# BruteForceRule
# -------------------------


def test_brute_force_fires_above_the_limit():
    # RETO: 6 failed logins in a row → one brute force alert
    context = make_context(
        EventType.LOGIN_FAILED, failed_login_count=MAX_FAILED_LOGINS + 1
    )

    detection = BruteForceRule().evaluate(context)

    assert detection is not None
    assert detection.rule == "brute_force"
    assert detection.severity == AlertSeverity.HIGH
    assert detection.subject == USER
    assert detection.event_ids == (context.event.id,)


def test_brute_force_does_not_fire_at_the_limit():
    # RETO: 5 failed logins → no alert
    context = make_context(EventType.LOGIN_FAILED, failed_login_count=MAX_FAILED_LOGINS)

    assert BruteForceRule().evaluate(context) is None


@pytest.mark.parametrize("count", [0, 1, MAX_FAILED_LOGINS - 1])
def test_brute_force_does_not_fire_below_the_limit(count):
    context = make_context(EventType.LOGIN_FAILED, failed_login_count=count)

    assert BruteForceRule().evaluate(context) is None


def test_brute_force_keeps_firing_well_above_the_limit():
    # The 7th, 8th... failed logins fire too; the use case avoids a second alert
    context = make_context(EventType.LOGIN_FAILED, failed_login_count=50)

    assert BruteForceRule().evaluate(context) is not None


@pytest.mark.parametrize(
    "event_type",
    [t for t in EventType if t != EventType.LOGIN_FAILED],
)
def test_brute_force_ignores_other_event_types(event_type):
    # Even with a high counter: only login_failed counts
    context = make_context(event_type, failed_login_count=50)

    assert BruteForceRule().evaluate(context) is None
