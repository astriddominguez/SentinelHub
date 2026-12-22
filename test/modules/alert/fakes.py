from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.modules.alert.application.interfaces import IAlertRepository
from app.modules.alert.domain.entities import Alert
from app.modules.alert.domain.enums import OPEN_ALERT_STATUSES


class InMemoryAlertRepository(IAlertRepository):
    """IAlertRepository kept in a dict, for tests that don't need PostgreSQL."""

    def __init__(self) -> None:
        self.alerts: dict[UUID, Alert] = {}

    # CREATE
    async def create(self, alert: Alert) -> Alert:
        # PostgreSQL fills id and the dates when the alert is saved: do the same,
        # on a copy, so the alert passed in is not modified.
        now = datetime.now(UTC)
        created = replace(alert, id=uuid4(), created_at=now, updated_at=now)
        self.alerts[created.id] = created
        return created

    # READ
    async def get_by_id(self, alert_id: UUID) -> Alert | None:
        alert = self.alerts.get(alert_id)
        return alert if alert is not None and alert.is_active else None

    async def get_open_by_rule_and_subject(
        self, rule: str, subject: str
    ) -> Alert | None:
        matches = [
            alert
            for alert in self.alerts.values()
            if alert.rule == rule
            and alert.subject == subject
            and alert.status in OPEN_ALERT_STATUSES
            and alert.is_active
        ]
        if not matches:
            return None

        # Like PostgresAlertRepository: the most recent one
        return max(matches, key=lambda alert: alert.created_at)
