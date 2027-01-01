from http import HTTPStatus
from typing import Any

from app.modules.audit.domain.enums import AuditAction, AuditEntity
from app.modules.audit.presentation.schemas import GetAllResponse
from app.modules.shared.domain.enums import ResponseMessages
from app.modules.shared.presentation.schemas import StandardResponse

AUDIT_LOG_EXAMPLE: dict[str, Any] = {
    "id": "8a1b2c3d-4e5f-4a6b-9c7d-0e1f2a3b4c5d",
    "created_at": "2026-12-22T11:15:07.480000Z",
    "user_id": "3f1e018a-9ed6-494b-90af-d7590b6621e1",
    "action": AuditAction.ALERT_STATUS_CHANGED.value,
    "entity": AuditEntity.ALERT.value,
    "entity_id": "87c0e16d-8068-4495-86d8-96f2412dfb6a",
    "old_value": {"status": "new"},
    "new_value": {"status": "in_review"},
}

# MODULE DOCS
router_docs: dict[str, Any] = {
    "prefix": "/api/v1/audit",
    "tags": ["Audit"],
    "responses": {
        400: {
            "model": StandardResponse,
            "description": "Bad Request",
            "content": {
                "application/json": {
                    "examples": {
                        "Bad Request": {
                            "summary": "The request could not be understood or was missing required parameters.",
                            "value": {
                                "code": 400,
                                "method": "GET",
                                "path": "/api/v1/audit",
                                "timestamp": "2026-07-15T12:34:56Z",
                                "details": {
                                    "message": ResponseMessages.VALIDATION_ERROR.value,
                                    "data": {
                                        "error": "The request is missing required parameters."
                                    },
                                },
                            },
                        },
                    },
                },
            },
        },
        401: {
            "model": StandardResponse,
            "description": "Unauthorized",
            "content": {
                "application/json": {
                    "examples": {
                        "Unauthorized": {
                            "summary": "Authentication is required and has failed or has not yet been provided.",
                            "value": {
                                "code": 401,
                                "method": "GET",
                                "path": "/api/v1/audit",
                                "timestamp": "2026-07-15T12:34:56Z",
                                "details": {
                                    "message": ResponseMessages.UNAUTHORIZED_ERROR.value,
                                    "data": {
                                        "error": "Authentication credentials were missing or incorrect."
                                    },
                                },
                            },
                        },
                    },
                },
            },
        },
        403: {
            "model": StandardResponse,
            "description": "Forbidden",
            "content": {
                "application/json": {
                    "examples": {
                        "Forbidden": {
                            "summary": "The request was valid, but the server is refusing action.",
                            "value": {
                                "code": 403,
                                "method": "GET",
                                "path": "/api/v1/audit",
                                "timestamp": "2026-07-15T12:34:56Z",
                                "details": {
                                    "message": ResponseMessages.AUTHORIZATION_ERROR.value,
                                    "data": {
                                        "error": "You do not have permission to access this resource."
                                    },
                                },
                            },
                        },
                    },
                }
            },
        },
        405: {
            "model": StandardResponse,
            "description": "Method Not Allowed",
            "content": {
                "application/json": {
                    "examples": {
                        "Method Not Allowed": {
                            "summary": "The method is not allowed for the requested URL.",
                            "value": {
                                "code": 405,
                                "method": "PUT",
                                "path": "/api/v1/audit",
                                "timestamp": "2026-07-15T12:34:56Z",
                                "details": {
                                    "message": ResponseMessages.METHOD_NOT_ALLOWED.value,
                                    "data": {
                                        "error": "The method is not allowed for the requested URL."
                                    },
                                },
                            },
                        },
                    },
                },
            },
        },
        422: {
            "model": StandardResponse,
            "description": "Form Validation Error",
            "content": {
                "application/json": {
                    "examples": {
                        "Form Validation Error": {
                            "summary": "The request was well-formed but was unable to be followed due to semantic errors.",
                            "value": {
                                "code": 422,
                                "method": "GET",
                                "path": "/api/v1/audit",
                                "timestamp": "2026-07-15T12:34:56Z",
                                "details": {
                                    "message": ResponseMessages.VALIDATION_ERROR.value,
                                    "data": {
                                        "error": "The request contains semantic errors and cannot be processed."
                                    },
                                },
                            },
                        },
                    },
                }
            },
        },
        500: {
            "model": StandardResponse,
            "description": "Internal Server Error",
            "content": {
                "application/json": {
                    "examples": {
                        "Internal Server Error": {
                            "summary": "An unexpected error occurred while processing the request.",
                            "value": {
                                "code": 500,
                                "method": "GET",
                                "path": "/api/v1/audit",
                                "timestamp": "2026-07-15T12:34:56Z",
                                "details": {
                                    "message": ResponseMessages.INTERNAL_ERROR.value,
                                    "data": {"error": "An unexpected error occurred."},
                                },
                            },
                        },
                    },
                }
            },
        },
        502: {
            "model": StandardResponse,
            "description": "Bad Gateway",
            "content": {
                "application/json": {
                    "examples": {
                        "Bad Gateway": {
                            "summary": "The server received an invalid response from the upstream server while acting as a gateway or proxy.",
                            "value": {
                                "code": 502,
                                "method": "GET",
                                "path": "/api/v1/audit",
                                "timestamp": "2026-07-15T12:34:56Z",
                                "details": {
                                    "message": ResponseMessages.BAD_GATEWAY.value,
                                    "data": {
                                        "error": "The server received an invalid response from the upstream server."
                                    },
                                },
                            },
                        },
                    },
                },
            },
        },
        504: {
            "model": StandardResponse,
            "description": "Gateway Timeout",
            "content": {
                "application/json": {
                    "examples": {
                        "Gateway Timeout": {
                            "summary": "The server, while acting as a gateway or proxy, did not receive a timely response from the upstream server.",
                            "value": {
                                "code": 504,
                                "method": "GET",
                                "path": "/api/v1/audit",
                                "timestamp": "2026-07-15T12:34:56Z",
                                "details": {
                                    "message": ResponseMessages.GATEWAY_TIMEOUT.value,
                                    "data": {
                                        "error": "The server did not receive a timely response from the upstream server."
                                    },
                                },
                            },
                        },
                    },
                },
            },
        },
    },
}


get_all_docs: dict[str, Any] = {
    "summary": "Endpoint to retrieve audit log entries, filtered and paginated.",
    "description": (
        "Retrieve the audit log entries, paginated and sorted by creation date. They can be "
        "filtered by user, action, entity type, entity identifier and creation date range "
        "(start_date and end_date are inclusive; dates without a time zone are read as UTC). "
        "A start_date later than end_date is rejected with 422. Requires an authenticated "
        "session with the admin role: viewers and analysts receive 403, unauthenticated "
        "clients receive 401."
    ),
    "response_description": "The response contains a page of audit log entries and the pagination metadata.",
    "status_code": HTTPStatus.OK,
    "response_model": GetAllResponse,
    "include_in_schema": True,
    "responses": {
        200: {
            "description": "Successful Response",
            "model": GetAllResponse,
            "content": {
                "application/json": {
                    "examples": {
                        "Audit Logs Retrieved Successfully": {
                            "summary": "Audit Logs Retrieved Successfully",
                            "value": {
                                "code": 200,
                                "method": "GET",
                                "path": "/api/v1/audit",
                                "timestamp": "2026-12-10T10:30:00Z",
                                "details": {
                                    "message": ResponseMessages.RETRIEVED.value,
                                    "data": {
                                        "audit_logs": [AUDIT_LOG_EXAMPLE],
                                        "pagination": {
                                            "total": 1,
                                            "page": 1,
                                            "limit": 20,
                                            "total_pages": 1,
                                            "has_next": False,
                                            "has_prev": False,
                                        },
                                    },
                                },
                            },
                        },
                    }
                }
            },
        },
        422: {
            "model": StandardResponse,
            "description": "Invalid Date Range",
            "content": {
                "application/json": {
                    "examples": {
                        "Invalid Date Range": {
                            "summary": "start_date is later than end_date.",
                            "value": {
                                "code": 422,
                                "method": "GET",
                                "path": "/api/v1/audit",
                                "timestamp": "2026-12-10T10:30:00Z",
                                "details": {
                                    "message": ResponseMessages.VALIDATION_ERROR.value,
                                    "data": {
                                        "errors": "Start date cannot be later than end date."
                                    },
                                },
                            },
                        },
                    },
                },
            },
        },
    },
}
