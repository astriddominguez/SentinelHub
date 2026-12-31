from http import HTTPStatus

from app.modules.shared.application.exceptions import StandardException
from app.modules.shared.domain.enums import ResponseMessages


# GENERIC EXCEPTIONS
class AuditException(StandardException):
    def __init__(self) -> None:
        super().__init__(
            status_code=HTTPStatus.INTERNAL_SERVER_ERROR,
            message=ResponseMessages.INTERNAL_ERROR.value,
            data={
                "errors": "An unexpected error occurred while processing the request at the audit module."
            },
        )


# FILTER EXCEPTIONS
class AuditInvalidDateRangeException(StandardException):
    def __init__(self) -> None:
        super().__init__(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            message=ResponseMessages.VALIDATION_ERROR.value,
            data={"errors": "Start date cannot be later than end date."},
        )
