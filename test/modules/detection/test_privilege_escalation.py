import pytest

from app.modules.alert.domain.enums import AlertSeverity
from app.modules.detection.domain.rules.privilege_escalation import (
    PrivilegeEscalationRule,
)
from app.modules.events.domain.enums import EventType
from test.modules.detection.helpers import USER, make_context


# -------------------------
# PrivilegeEscalationRule
# -------------------------
def test_privilege_escalation_fires_when_admin_role_is_granted():
    context = make_context(EventType.PERMISSION_CHANGED, {"new_role": "admin"})

    detection = PrivilegeEscalationRule().evaluate(context)

    assert detection is not None
    assert detection.rule == "privilege_escalation"
    assert detection.severity == AlertSeverity.CRITICAL
    assert detection.subject == USER
    assert detection.event_ids == (context.event.id,)


@pytest.mark.parametrize("new_role", ["viewer", "analyst"])
def test_privilege_escalation_ignores_non_admin_roles(new_role):
    context = make_context(EventType.PERMISSION_CHANGED, {"new_role": new_role})

    assert PrivilegeEscalationRule().evaluate(context) is None


def test_privilege_escalation_ignores_details_without_new_role():
    context = make_context(EventType.PERMISSION_CHANGED, {})

    assert PrivilegeEscalationRule().evaluate(context) is None


@pytest.mark.parametrize(
    "event_type",
    [t for t in EventType if t != EventType.PERMISSION_CHANGED],
)
def test_privilege_escalation_ignores_other_event_types(event_type):
    # Even with new_role=admin: only permission_changed counts
    context = make_context(event_type, {"new_role": "admin"})

    assert PrivilegeEscalationRule().evaluate(context) is None
