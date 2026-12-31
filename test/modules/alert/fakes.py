from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.modules.alert.application.exceptions import AlertIdNotFoundException
from app.modules.alert.application.interfaces import IAlertRepository
from app.modules.alert.domain.entities import Alert, AlertList
from app.modules.alert.domain.enums import (
    OPEN_ALERT_STATUSES,
    AlertSeverity,
    AlertStatus,
)
from app.modules.shared.domain.entities import Pagination
from app.modules.shared.domain.enums import SortOrder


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
        if alert is None or not alert.is_active:
            return None
        # A copy, like a new row read from PostgreSQL: changing it must not
        # change what is stored until update() is called.
        return replace(alert)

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

    async def get_filtered(
        self,
        pagination: Pagination,
        status: AlertStatus | None = None,
        severity: AlertSeverity | None = None,
        assigned_to: UUID | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> AlertList:
        # Same filters, order and pagination as PostgresAlertRepository
        matches = [
            alert
            for alert in self.alerts.values()
            if alert.is_active
            and (status is None or alert.status == status)
            and (severity is None or alert.severity == severity)
            and (assigned_to is None or alert.assigned_to == assigned_to)
            and (start_date is None or alert.created_at >= start_date)
            and (end_date is None or alert.created_at <= end_date)
        ]
        matches.sort(
            key=lambda alert: alert.created_at,
            reverse=pagination.sort_order == SortOrder.DESC,
        )
        page = matches[pagination.offset : pagination.offset + pagination.per_page]
        return AlertList(items=page, total=len(matches))

    # UPDATE
    async def update(self, alert: Alert) -> Alert:
        stored = self.alerts.get(alert.id)
        # Like PostgresAlertRepository: a missing or inactive alert is an error
        if stored is None or not stored.is_active:
            raise AlertIdNotFoundException(alert_id=str(alert.id))

        # Only the fields PostgresAlertRepository saves, on a copy; updated_at
        # is set as PostgreSQL does with onupdate.
        updated = replace(
            stored,
            status=alert.status,
            assigned_to=alert.assigned_to,
            incident_id=alert.incident_id,
            updated_at=datetime.now(UTC),
        )
        self.alerts[updated.id] = updated
        return updated
