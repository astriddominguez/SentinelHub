from http import HTTPStatus

from app.modules.shared.application.exceptions import StandardException
from app.modules.shared.domain.enums import ResponseMessages


# GENERIC EXCEPTIONS
class EventException(StandardException):
    def __init__(self) -> None:
        super().__init__(
            status_code=HTTPStatus.INTERNAL_SERVER_ERROR,
            message=ResponseMessages.INTERNAL_ERROR.value,
            data={
                "errors": "An unexpected error occurred while processing the request at the event module."
            },
        )


# SPECIFIC EXCEPTIONS
class EventInvalidDateRangeException(StandardException):
    def __init__(self) -> None:
        super().__init__(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            message=ResponseMessages.VALIDATION_ERROR.value,
            data={"errors": "Start date cannot be later than end date."},
        )


class EventIdNotFoundException(StandardException):
    def __init__(self, event_id: str) -> None:
        super().__init__(
            status_code=HTTPStatus.NOT_FOUND,
            message=ResponseMessages.RESOURCE_NOT_FOUND.value,
            data={"errors": f"Event with identifier '{event_id}' not found."},
        )
