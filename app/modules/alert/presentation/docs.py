from http import HTTPStatus
from typing import Any

from app.modules.alert.domain.enums import AlertSeverity, AlertStatus
from app.modules.alert.presentation.schemas import (
    GetAllResponse,
    GetResponse,
)
from app.modules.shared.domain.enums import ResponseMessages
from app.modules.shared.presentation.schemas import StandardResponse

ALERT_ID_EXAMPLE = "87c0e16d-8068-4495-86d8-96f2412dfb6a"
ASSIGNEE_ID_EXAMPLE = "3f1e018a-9ed6-494b-90af-d7590b6621e1"

ALERT_EXAMPLE: dict[str, Any] = {
    "id": ALERT_ID_EXAMPLE,
    "created_at": "2026-12-22T09:15:42.123000Z",
    "updated_at": "2026-12-22T09:15:42.123000Z",
    "rule": "brute_force",
    "severity": AlertSeverity.HIGH.value,
    "status": AlertStatus.NEW.value,
    "subject": "jdoe",
    "event_ids": ["c8a5b704-1c70-411a-a3ab-57167b3e7e19"],
    "assigned_to": None,
    "incident_id": None,
}

# MODULE DOCS
router_docs: dict[str, Any] = {
    "prefix": "/api/v1/alert",
    "tags": ["Alert"],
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
                                "path": "/api/v1/alert",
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
                                "path": "/api/v1/alert",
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
                                "path": "/api/v1/alert",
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
                                "path": "/api/v1/alert",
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
                                "path": "/api/v1/alert",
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
                                "path": "/api/v1/alert",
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
                                "path": "/api/v1/alert",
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
                                "path": "/api/v1/alert",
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

# ENDPOINT DOCS

# READ
get_all_docs: dict[str, Any] = {
    "summary": "Endpoint to retrieve security alerts, filtered and paginated.",
    "description": (
        "Retrieve the stored security alerts, paginated and sorted by creation date. They "
        "can be filtered by status, severity, assigned analyst and creation date range "
        "(start_date and end_date are inclusive; dates without a time zone are read as UTC). "
        "A start_date later than end_date is rejected with 422. Requires an authenticated "
        "session with any role (viewer, analyst or admin): unauthenticated clients receive 401."
    ),
    "response_description": "The response contains a page of alerts and the pagination metadata.",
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
                        "Alerts Retrieved Successfully": {
                            "summary": "Alerts Retrieved Successfully",
                            "value": {
                                "code": 200,
                                "method": "GET",
                                "path": "/api/v1/alert",
                                "timestamp": "2026-12-10T10:30:00Z",
                                "details": {
                                    "message": ResponseMessages.RETRIEVED.value,
                                    "data": {
                                        "alerts": [ALERT_EXAMPLE],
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
                                "path": "/api/v1/alert",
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

get_docs: dict[str, Any] = {
    "summary": "Endpoint to retrieve a single security alert by its identifier.",
    "description": (
        "Retrieve all stored data of a single security alert by its identifier. "
        "Requires an authenticated session with any role (viewer, analyst or admin): "
        "unauthenticated clients receive 401."
    ),
    "response_description": "The response contains all stored data of the alert.",
    "status_code": HTTPStatus.OK,
    "response_model": GetResponse,
    "include_in_schema": True,
    "responses": {
        200: {
            "description": "Successful Response",
            "model": GetResponse,
            "content": {
                "application/json": {
                    "examples": {
                        "Alert Retrieved Successfully": {
                            "summary": "Alert Retrieved Successfully",
                            "value": {
                                "code": 200,
                                "method": "GET",
                                "path": f"/api/v1/alert/{ALERT_ID_EXAMPLE}",
                                "timestamp": "2026-12-10T10:30:00Z",
                                "details": {
                                    "message": ResponseMessages.RETRIEVED.value,
                                    "data": ALERT_EXAMPLE,
                                },
                            },
                        },
                    }
                }
            },
        },
        404: {
            "model": StandardResponse,
            "description": "Not Found",
            "content": {
                "application/json": {
                    "examples": {
                        "Not Found": {
                            "summary": "The requested alert was not found.",
                            "value": {
                                "code": 404,
                                "method": "GET",
                                "path": f"/api/v1/alert/{ALERT_ID_EXAMPLE}",
                                "timestamp": "2026-12-10T10:30:00Z",
                                "details": {
                                    "message": ResponseMessages.RESOURCE_NOT_FOUND.value,
                                    "data": {
                                        "errors": f"Alert with identifier '{ALERT_ID_EXAMPLE}' not found."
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

# PATCH
update_docs: dict[str, Any] = {
    "summary": "Endpoint to update a security alert's status and/or assigned analyst.",
    "description": (
        "Update the status and/or assigned analyst of a security alert "
        "identified by its identifier. Only the provided fields are updated; "
        "omitted fields remain unchanged. Every change is recorded in the audit "
        "log. Requires an authenticated session with the analyst or admin role: "
        "viewers receive 403."
    ),
    "response_description": "The response contains the updated alert data, including its current status and assigned analyst.",
    "status_code": HTTPStatus.OK,
    "response_model": GetResponse,
    "include_in_schema": True,
    "responses": {
        200: {
            "description": "Successful Response",
            "model": GetResponse,
            "content": {
                "application/json": {
                    "examples": {
                        "Alert Updated Successfully": {
                            "summary": "Alert Updated Successfully",
                            "value": {
                                "code": 200,
                                "method": "PATCH",
                                "path": f"/api/v1/alert/{ALERT_ID_EXAMPLE}",
                                "timestamp": "2026-12-10T10:30:00Z",
                                "details": {
                                    "message": ResponseMessages.UPDATED.value,
                                    "data": ALERT_EXAMPLE,
                                },
                            },
                        },
                    }
                }
            },
        },
        404: {
            "model": StandardResponse,
            "description": "Not Found",
            "content": {
                "application/json": {
                    "examples": {
                        "Not Found": {
                            "summary": "The requested alert was not found.",
                            "value": {
                                "code": 404,
                                "method": "PATCH",
                                "path": f"/api/v1/alert/{ALERT_ID_EXAMPLE}",
                                "timestamp": "2026-12-10T10:30:00Z",
                                "details": {
                                    "message": ResponseMessages.RESOURCE_NOT_FOUND.value,
                                    "data": {
                                        "errors": f"Alert with identifier '{ALERT_ID_EXAMPLE}' not found."
                                    },
                                },
                            },
                        },
                    },
                },
            },
        },
        409: {
            "model": StandardResponse,
            "description": "Conflict",
            "content": {
                "application/json": {
                    "examples": {
                        "Invalid Status Transition": {
                            "summary": "The status flow doesn't allow this change.",
                            "value": {
                                "code": 409,
                                "method": "PATCH",
                                "path": f"/api/v1/alert/{ALERT_ID_EXAMPLE}",
                                "timestamp": "2026-12-10T10:30:00Z",
                                "details": {
                                    "message": ResponseMessages.STATE_CONFLICT.value,
                                    "data": {
                                        "errors": [
                                            "Alert status can't change from 'resolved' to 'new'."
                                        ]
                                    },
                                },
                            },
                        },
                        "Closed Alert": {
                            "summary": "A resolved or false positive alert can't be assigned.",
                            "value": {
                                "code": 409,
                                "method": "PATCH",
                                "path": f"/api/v1/alert/{ALERT_ID_EXAMPLE}",
                                "timestamp": "2026-12-10T10:30:00Z",
                                "details": {
                                    "message": ResponseMessages.STATE_CONFLICT.value,
                                    "data": {
                                        "errors": [
                                            "Alert can't be assigned because it is 'resolved'."
                                        ]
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
            "description": "Unprocessable Entity",
            "content": {
                "application/json": {
                    "examples": {
                        "Assignee Not Found": {
                            "summary": "The user to assign doesn't exist or is not active.",
                            "value": {
                                "code": 422,
                                "method": "PATCH",
                                "path": f"/api/v1/alert/{ALERT_ID_EXAMPLE}",
                                "timestamp": "2026-12-10T10:30:00Z",
                                "details": {
                                    "message": ResponseMessages.VALIDATION_ERROR.value,
                                    "data": {
                                        "errors": [
                                            f"User with identifier '{ASSIGNEE_ID_EXAMPLE}' not found."
                                        ]
                                    },
                                },
                            },
                        },
                        "Invalid Assignee Role": {
                            "summary": "Only analysts and admins can be assigned.",
                            "value": {
                                "code": 422,
                                "method": "PATCH",
                                "path": f"/api/v1/alert/{ALERT_ID_EXAMPLE}",
                                "timestamp": "2026-12-10T10:30:00Z",
                                "details": {
                                    "message": ResponseMessages.VALIDATION_ERROR.value,
                                    "data": {
                                        "errors": [
                                            f"User with identifier '{ASSIGNEE_ID_EXAMPLE}' can't be assigned: only analysts and admins can be assigned to an alert."
                                        ]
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
