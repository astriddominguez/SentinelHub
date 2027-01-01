from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.modules.incident.application.interfaces import IIncidentRepository
from app.modules.incident.domain.entities import Incident, IncidentList
from app.modules.incident.domain.enums import IncidentStatus
from app.modules.shared.domain.entities import Pagination
from app.modules.shared.domain.enums import SortOrder


class InMemoryIncidentRepository(IIncidentRepository):
    """IIncidentRepository kept in a dict, for tests that don't need PostgreSQL."""

    def __init__(self) -> None:
        self.incidents: dict[UUID, Incident] = {}

    # CREATE
    async def create(self, incident: Incident) -> Incident:
        # PostgreSQL fills id and the dates: do the same, on a copy.
        now = datetime.now(UTC)
        created = replace(incident, id=uuid4(), created_at=now, updated_at=now)
        self.incidents[created.id] = created
        return replace(created)

    # READ
    async def get_by_id(self, incident_id: UUID) -> Incident | None:
        incident = self.incidents.get(incident_id)
        if incident is None or not incident.is_active:
            return None
        # A copy, like a new row read from the database
        return replace(incident)

    async def get_filtered(
        self, pagination: Pagination, status: IncidentStatus | None = None
    ) -> IncidentList:
        matches = [
            incident
            for incident in self.incidents.values()
            if incident.is_active and (status is None or incident.status is status)
        ]
        matches.sort(
            key=lambda incident: incident.created_at,
            reverse=pagination.sort_order == SortOrder.DESC,
        )
        page = matches[pagination.offset : pagination.offset + pagination.per_page]
        return IncidentList(items=page, total=len(matches))
