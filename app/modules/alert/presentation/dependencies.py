from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.modules.alert.application.interfaces import IAlertRepository
from app.modules.alert.application.use_cases import AlertUseCases, UpdateAlert
from app.modules.alert.infrastructure.repositories import PostgresAlertRepository
from app.modules.audit.application.interfaces import IAuditRepository
from app.modules.audit.presentation.dependencies import get_audit_repository
from app.modules.shared.application.interfaces import IUnitOfWork
from app.modules.shared.presentation.dependencies import get_unit_of_work
from app.modules.user.application.interfaces import IUserRepository
from app.modules.user.presentation.dependencies import get_user_repository


def get_alert_repository(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> IAlertRepository:
    return PostgresAlertRepository(session=session)


def get_alert_use_cases(
    repository: Annotated[IAlertRepository, Depends(get_alert_repository)],
) -> AlertUseCases:
    return AlertUseCases(repository=repository)


def get_update_alert(
    alert_repository: Annotated[IAlertRepository, Depends(get_alert_repository)],
    audit_repository: Annotated[IAuditRepository, Depends(get_audit_repository)],
    user_repository: Annotated[IUserRepository, Depends(get_user_repository)],
    unit_of_work: Annotated[IUnitOfWork, Depends(get_unit_of_work)],
) -> UpdateAlert:
    return UpdateAlert(
        alert_repository=alert_repository,
        audit_repository=audit_repository,
        user_repository=user_repository,
        unit_of_work=unit_of_work,
    )
