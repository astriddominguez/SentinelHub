from http import HTTPStatus

from app.modules.shared.application.exceptions import StandardException
from app.modules.shared.domain.entities import DomainError
from app.modules.shared.domain.enums import ResponseMessages


# GENERIC EXCEPTIONS
class IncidentException(StandardException):
    def __init__(self) -> None:
        super().__init__(
            status_code=HTTPStatus.INTERNAL_SERVER_ERROR,
            message=ResponseMessages.INTERNAL_ERROR.value,
            data={
                "errors": "An unexpected error occurred while processing the request at the incident module."
            },
        )


# NOT FOUND EXCEPTIONS
class IncidentIdNotFoundException(StandardException):
    def __init__(self, incident_id: str) -> None:
        super().__init__(
            status_code=HTTPStatus.NOT_FOUND,
            message=ResponseMessages.RESOURCE_NOT_FOUND.value,
            data={"errors": f"Incident with identifier '{incident_id}' not found."},
        )


# VALIDATION EXCEPTIONS
class IncidentAlertNotFoundException(StandardException):
    """
    An alert_id of the body doesn't exist: 422, not 404, because the URL is
    fine and the wrong value is in the body (like the assignee of an alert).
    """

    def __init__(self, alert_id: str) -> None:
        super().__init__(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            message=ResponseMessages.VALIDATION_ERROR.value,
            data={"errors": [f"Alert with identifier '{alert_id}' not found."]},
        )


# CONFLICT EXCEPTIONS
class IncidentAlertConflictException(StandardException):
    """An alert can't be grouped because it already belongs to an incident."""

    def __init__(self, error: DomainError) -> None:
        super().__init__(
            status_code=HTTPStatus.CONFLICT,
            message=ResponseMessages.STATE_CONFLICT.value,
            data={"errors": [error.message]},
        )
