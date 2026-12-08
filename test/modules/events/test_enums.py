import pytest

from app.modules.events.domain.enums import EventType


@pytest.mark.parametrize(
    ("event_type", "value"),
    [
        (EventType.LOGIN_SUCCESS, "login_success"),
        (EventType.LOGIN_FAILED, "login_failed"),
        (EventType.PERMISSION_CHANGED, "permission_changed"),
        (EventType.FILE_ACCESS, "file_access"),
        (EventType.PASSWORD_RESET, "password_reset"),
    ],
)
def test_event_type_values(event_type, value):
    # These strings are the API contract: changing one breaks every client.
    assert event_type.value == value
    assert EventType(value) is event_type


def test_event_type_has_five_members():
    assert len(EventType) == 5


def test_event_type_rejects_unknown_value():
    with pytest.raises(ValueError):
        EventType("hacked")
