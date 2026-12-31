from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.modules.alert.application.interfaces import IAlertRepository
from app.modules.alert.presentation.dependencies import get_alert_repository
from app.modules.audit.application.interfaces import IAuditRepository
from app.modules.audit.presentation.dependencies import get_audit_repository
from app.modules.incident.application.interfaces import IIncidentRepository
from app.modules.incident.application.use_cases import (
    CreateIncident,
    IncidentUseCases,
)
from app.modules.incident.infrastructure.repositories import (
    PostgresIncidentRepository,
)
from app.modules.shared.application.interfaces import IUnitOfWork
from app.modules.shared.presentation.dependencies import get_unit_of_work


def get_incident_repository(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> IIncidentRepository:
    return PostgresIncidentRepository(session=session)


def get_incident_use_cases(
    repository: Annotated[IIncidentRepository, Depends(get_incident_repository)],
) -> IncidentUseCases:
    return IncidentUseCases(repository=repository)


def get_create_incident(
    incident_repository: Annotated[
        IIncidentRepository, Depends(get_incident_repository)
    ],
    alert_repository: Annotated[IAlertRepository, Depends(get_alert_repository)],
    audit_repository: Annotated[IAuditRepository, Depends(get_audit_repository)],
    unit_of_work: Annotated[IUnitOfWork, Depends(get_unit_of_work)],
) -> CreateIncident:
    return CreateIncident(
        incident_repository=incident_repository,
        alert_repository=alert_repository,
        audit_repository=audit_repository,
        unit_of_work=unit_of_work,
    )
