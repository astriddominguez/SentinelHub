from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.modules.alert.application.interfaces import IAlertRepository
from app.modules.alert.application.use_cases import AlertUseCases
from app.modules.alert.infrastructure.repositories import PostgresAlertRepository


def get_alert_repository(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> IAlertRepository:
    return PostgresAlertRepository(session=session)


def get_alert_use_cases(
    repository: Annotated[IAlertRepository, Depends(get_alert_repository)],
) -> AlertUseCases:
    return AlertUseCases(repository=repository)
