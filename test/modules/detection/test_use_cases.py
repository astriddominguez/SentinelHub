from unittest.mock import AsyncMock

import pytest

from app.modules.alert.domain.enums import AlertSeverity, AlertStatus
from app.modules.detection.application.exceptions import DetectionException
from app.modules.detection.application.use_cases import EvaluateEvent
from app.modules.detection.domain.rules.brute_force import (
    MAX_FAILED_LOGINS,
    WINDOW_SECONDS,
    BruteForceRule,
)
from app.modules.detection.domain.rules.privilege_escalation import (
    PrivilegeEscalationRule,
)
from app.modules.detection.domain.rules.unusual_access import UnusualAccessRule
from app.modules.events.domain.entities import Event
from app.modules.events.domain.enums import EventType
from test.modules.alert.fakes import InMemoryAlertRepository
from test.modules.detection.fakes import InMemoryEventCounter, InMemoryUsualCountryStore

pytestmark = pytest.mark.anyio

USER = "jdoe"

# -------------------------
# Fixtures
# -------------------------


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def alert_repository() -> InMemoryAlertRepository:
    return InMemoryAlertRepository()


@pytest.fixture
def event_counter() -> InMemoryEventCounter:
    return InMemoryEventCounter()


@pytest.fixture
def usual_country_store() -> InMemoryUsualCountryStore:
    return InMemoryUsualCountryStore()


@pytest.fixture
def use_case(alert_repository, event_counter, usual_country_store) -> EvaluateEvent:
    # The fakes are separate fixtures so a test can also look inside them
    # (pytest gives the same object to every fixture of one test).
    return EvaluateEvent(
        rules=[PrivilegeEscalationRule(), BruteForceRule(), UnusualAccessRule()],
        event_counter=event_counter,
        usual_country_store=usual_country_store,
        alert_repository=alert_repository,
    )


async def send_failed_logins(
    use_case: EvaluateEvent, count: int, user: str = USER
) -> None:
    for _ in range(count):
        await use_case.evaluate(Event(type=EventType.LOGIN_FAILED, user=user))


async def login(use_case: EvaluateEvent, country: str | None):
    return await use_case.evaluate(
        Event(type=EventType.LOGIN_SUCCESS, user=USER, country=country)
    )


# -------------------------
# Brute force
# -------------------------


async def test_five_failed_logins_create_no_alert(use_case, alert_repository):
    # RETO: "Enviar 5 no genera ninguna"
    await send_failed_logins(use_case, MAX_FAILED_LOGINS)

    assert alert_repository.alerts == {}


async def test_six_failed_logins_create_one_brute_force_alert(
    use_case, alert_repository
):
    # RETO: "Enviar 6 logins fallidos seguidos genera una sola alerta"
    await send_failed_logins(use_case, MAX_FAILED_LOGINS + 1)

    alerts = list(alert_repository.alerts.values())
    assert len(alerts) == 1
    assert alerts[0].rule == "brute_force"
    assert alerts[0].severity == AlertSeverity.HIGH
    assert alerts[0].status == AlertStatus.NEW
    assert alerts[0].subject == USER


async def test_many_failed_logins_still_create_one_alert(use_case, alert_repository):
    # The 7th, 8th... failed logins find the open alert and don't duplicate it
    await send_failed_logins(use_case, 20)

    assert len(alert_repository.alerts) == 1


async def test_failed_login_uses_the_brute_force_window(use_case, event_counter):
    await send_failed_logins(use_case, 1)

    assert event_counter.last_window_seconds == WINDOW_SECONDS
    assert event_counter.counts == {f"brute_force:{USER}": 1}


async def test_other_events_do_not_count_as_failed_logins(use_case, event_counter):
    await use_case.evaluate(Event(type=EventType.FILE_ACCESS, user=USER))

    assert event_counter.counts == {}


async def test_users_do_not_share_the_failed_login_counter(use_case, alert_repository):
    # 6 failed logins in total, but no user goes above the limit
    await send_failed_logins(use_case, 3, user="jdoe")
    await send_failed_logins(use_case, 3, user="ana")

    assert alert_repository.alerts == {}


async def test_resolved_alert_does_not_stop_a_new_one(use_case, alert_repository):
    await send_failed_logins(use_case, MAX_FAILED_LOGINS + 1)
    first = next(iter(alert_repository.alerts.values()))
    # An analyst resolves it (Alert is not frozen and the fake keeps the object)
    first.status = AlertStatus.RESOLVED

    await send_failed_logins(use_case, 1)

    assert len(alert_repository.alerts) == 2


# -------------------------
# Unusual access
# -------------------------


async def test_first_login_stores_usual_country_without_alert(
    use_case, usual_country_store
):
    created = await login(use_case, "ES")

    assert created == []
    assert usual_country_store.countries == {USER: "ES"}


async def test_login_from_another_country_creates_unusual_access_alert(use_case):
    await login(use_case, "ES")

    created = await login(use_case, "FR")

    assert len(created) == 1
    assert created[0].rule == "unusual_access"
    assert created[0].severity == AlertSeverity.MEDIUM
    assert created[0].subject == USER


async def test_usual_country_does_not_change_after_another_login(
    use_case, usual_country_store
):
    # The usual country is the one of the first login: an attacker logging in
    # from FR must not become the usual country
    await login(use_case, "ES")
    await login(use_case, "FR")

    assert usual_country_store.countries[USER] == "ES"


async def test_login_from_usual_country_creates_no_alert(use_case):
    await login(use_case, "ES")

    assert await login(use_case, "ES") == []


async def test_login_without_country_stores_nothing(use_case, usual_country_store):
    created = await login(use_case, None)

    assert created == []
    assert usual_country_store.countries == {}


# -------------------------
# Privilege escalation
# -------------------------


async def test_admin_role_granted_creates_critical_alert(use_case):
    event = Event(
        type=EventType.PERMISSION_CHANGED, user=USER, details={"new_role": "admin"}
    )

    created = await use_case.evaluate(event)

    assert len(created) == 1
    assert created[0].rule == "privilege_escalation"
    assert created[0].severity == AlertSeverity.CRITICAL
    assert created[0].event_ids == [event.id]


async def test_non_admin_role_creates_no_alert(use_case, alert_repository):
    await use_case.evaluate(
        Event(
            type=EventType.PERMISSION_CHANGED,
            user=USER,
            details={"new_role": "analyst"},
        )
    )

    assert alert_repository.alerts == {}


async def test_new_role_admin_in_another_event_type_creates_no_alert(
    use_case, alert_repository
):
    # Even with new_role=admin: only permission_changed counts
    await use_case.evaluate(
        Event(type=EventType.FILE_ACCESS, user=USER, details={"new_role": "admin"})
    )

    assert alert_repository.alerts == {}


# -------------------------
# General
# -------------------------


async def test_event_that_fires_no_rule_creates_nothing(use_case, alert_repository):
    created = await use_case.evaluate(Event(type=EventType.FILE_ACCESS, user=USER))

    assert created == []
    assert alert_repository.alerts == {}


async def test_returned_alerts_are_the_saved_ones(use_case, alert_repository):
    created = await use_case.evaluate(
        Event(
            type=EventType.PERMISSION_CHANGED, user=USER, details={"new_role": "admin"}
        )
    )

    assert created[0].id is not None
    assert alert_repository.alerts[created[0].id] == created[0]


# -------------------------
# Errors
# -------------------------


class BrokenRule:
    name = "broken_rule"

    def evaluate(self, context):
        raise RuntimeError("bug in the rule")


async def test_broken_rule_does_not_stop_the_other_rules(
    alert_repository, event_counter, usual_country_store
):
    use_case = EvaluateEvent(
        rules=[BrokenRule(), PrivilegeEscalationRule()],
        event_counter=event_counter,
        usual_country_store=usual_country_store,
        alert_repository=alert_repository,
    )

    created = await use_case.evaluate(
        Event(
            type=EventType.PERMISSION_CHANGED, user=USER, details={"new_role": "admin"}
        )
    )

    assert [alert.rule for alert in created] == ["privilege_escalation"]


async def test_repository_failure_raises_detection_exception(
    event_counter, usual_country_store
):
    alert_repository = AsyncMock()
    alert_repository.get_open_by_rule_and_subject.side_effect = RuntimeError(
        "database down"
    )
    use_case = EvaluateEvent(
        rules=[PrivilegeEscalationRule()],
        event_counter=event_counter,
        usual_country_store=usual_country_store,
        alert_repository=alert_repository,
    )

    with pytest.raises(DetectionException):
        await use_case.evaluate(
            Event(
                type=EventType.PERMISSION_CHANGED,
                user=USER,
                details={"new_role": "admin"},
            )
        )


async def test_counter_failure_raises_detection_exception(
    alert_repository, usual_country_store
):
    event_counter = AsyncMock()
    event_counter.increment.side_effect = ConnectionError("redis down")
    use_case = EvaluateEvent(
        rules=[BruteForceRule()],
        event_counter=event_counter,
        usual_country_store=usual_country_store,
        alert_repository=alert_repository,
    )

    with pytest.raises(DetectionException):
        await use_case.evaluate(Event(type=EventType.LOGIN_FAILED, user=USER))
