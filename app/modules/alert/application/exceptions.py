from http import HTTPStatus

from app.modules.shared.application.exceptions import StandardException
from app.modules.shared.domain.entities import DomainError
from app.modules.shared.domain.enums import ResponseMessages


# GENERIC EXCEPTIONS
class AlertException(StandardException):
    def __init__(self) -> None:
        super().__init__(
            status_code=HTTPStatus.INTERNAL_SERVER_ERROR,
            message=ResponseMessages.INTERNAL_ERROR.value,
            data={
                "errors": "An unexpected error occurred while processing the request at the alert module."
            },
        )


# SPECIFIC EXCEPTIONS
class AlertInvalidDateRangeException(StandardException):
    def __init__(self) -> None:
        super().__init__(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            message=ResponseMessages.VALIDATION_ERROR.value,
            data={"errors": "Start date cannot be later than end date."},
        )


class AlertIdNotFoundException(StandardException):
    def __init__(self, alert_id: str) -> None:
        super().__init__(
            status_code=HTTPStatus.NOT_FOUND,
            message=ResponseMessages.RESOURCE_NOT_FOUND.value,
            data={"errors": f"Alert with identifier '{alert_id}' not found."},
        )


class AlertStateConflictException(StandardException):
    """
    A change the alert doesn't allow in its current state (an invalid status
    transition or assignment). The domain error already has a clear message,
    so it is sent in data.
    """

    def __init__(self, error: DomainError) -> None:
        super().__init__(
            status_code=HTTPStatus.CONFLICT,
            message=ResponseMessages.STATE_CONFLICT.value,
            data={"errors": [error.message]},
        )


class AlertAssigneeNotFoundException(StandardException):
    """
    The user to assign doesn't exist or is not active. 422, not 404: the alert
    in the URL exists, what is wrong is a value of the body (assigned_to).
    """

    def __init__(self, assignee_id: str) -> None:
        super().__init__(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            message=ResponseMessages.VALIDATION_ERROR.value,
            data={"errors": [f"User with identifier '{assignee_id}' not found."]},
        )


class AlertInvalidAssigneeRoleException(StandardException):
    """The user to assign exists, but only analysts and admins can be assigned."""

    def __init__(self, assignee_id: str) -> None:
        super().__init__(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            message=ResponseMessages.VALIDATION_ERROR.value,
            data={
                "errors": [
                    (
                        f"User with identifier '{assignee_id}' can't be assigned: "
                        "only analysts and admins can be assigned to an alert."
                    )
                ]
            },
        )
