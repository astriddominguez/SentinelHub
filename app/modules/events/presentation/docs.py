from http import HTTPStatus
from typing import Any

from app.modules.events.domain.enums import EventType
from app.modules.events.presentation.schemas import (
    CreateEventResponse,
    GetAllResponse,
    GetResponse,
)
from app.modules.shared.domain.enums import ResponseMessages
from app.modules.shared.presentation.schemas import StandardResponse

EVENT_ID_EXAMPLE = "3f2504e0-4f89-11d3-9a0c-0305e82c3301"

EVENT_EXAMPLE: dict[str, Any] = {
    "id": EVENT_ID_EXAMPLE,
    "type": EventType.LOGIN_FAILED.value,
    "timestamp": "2026-12-10T09:15:42.123000Z",
    "user": "jdoe",
    "source_ip": "203.0.113.42",
    "country": "ES",
    "details": {"reason": "invalid_password", "attempt": 3},
}

# MODULE DOCS
router_docs: dict[str, Any] = {
    "prefix": "/api/v1/event",
    "tags": ["Event"],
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
                                "method": "POST",
                                "path": "/api/v1/event",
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
                                "method": "POST",
                                "path": "/api/v1/event",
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
                                "method": "POST",
                                "path": "/api/v1/event",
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
                                "path": "/api/v1/event",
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
                                "method": "POST",
                                "path": "/api/v1/event",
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
                                "method": "POST",
                                "path": "/api/v1/event",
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
                                "method": "POST",
                                "path": "/api/v1/event",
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
                                "method": "POST",
                                "path": "/api/v1/event",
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
# CREATE
create_docs: dict[str, Any] = {
    "summary": "Endpoint to register a new security event.",
    "description": (
        "Register a new security event (login attempts, file access, privilege changes...). "
        "The server assigns the event identifier and its timestamp (UTC); clients cannot set "
        "them. The source IP and the ISO 3166-1 alpha-2 country code are optional, and the "
        "free-form details object is limited in number of keys, depth and size. "
        "The user field is the account affected by the event, not the one registering it. "
        "Requires an authenticated session with the analyst or admin role: unauthenticated clients receive 401 and viewers receive 403."
    ),
    "response_description": "The response contains the identifier and the timestamp assigned to the event.",
    "status_code": HTTPStatus.CREATED,
    "response_model": CreateEventResponse,
    "include_in_schema": True,
    "responses": {
        201: {
            "description": "Successful Response",
            "model": CreateEventResponse,
            "content": {
                "application/json": {
                    "examples": {
                        "Event Created Successfully": {
                            "summary": "Event Created Successfully",
                            "value": {
                                "code": 201,
                                "method": "POST",
                                "path": "/api/v1/event",
                                "timestamp": "2026-12-10T09:15:42Z",
                                "details": {
                                    "message": ResponseMessages.CREATED.value,
                                    "data": {
                                        "id": EVENT_ID_EXAMPLE,
                                        "timestamp": "2026-12-10T09:15:42.123000Z",
                                    },
                                },
                            },
                        },
                    }
                }
            },
        },
    },
}

# READ
get_all_docs: dict[str, Any] = {
    "summary": "Endpoint to retrieve security events, filtered and paginated.",
    "description": (
        "Retrieve the stored security events, paginated and sorted by timestamp. They can be "
        "filtered by event type, user and date range (start_date and end_date are inclusive; "
        "dates without a time zone are read as UTC). A start_date later than end_date is "
        "rejected with 422. Requires an authenticated session with the analyst or admin role: unauthenticated clients receive 401 and viewers receive 403."
    ),
    "response_description": "The response contains a page of events and the pagination metadata.",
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
                        "Events Retrieved Successfully": {
                            "summary": "Events Retrieved Successfully",
                            "value": {
                                "code": 200,
                                "method": "GET",
                                "path": "/api/v1/event",
                                "timestamp": "2026-12-10T10:30:00Z",
                                "details": {
                                    "message": ResponseMessages.RETRIEVED.value,
                                    "data": {
                                        "events": [EVENT_EXAMPLE],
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
                                "path": "/api/v1/event",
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
    "summary": "Endpoint to retrieve a single security event by its identifier.",
    "description": (
        "Retrieve all stored data of a single security event by its identifier. "
        "Requires an authenticated session with the analyst or admin role: unauthenticated clients receive 401 and viewers receive 403."
    ),
    "response_description": "The response contains all stored data of the event.",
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
                        "Event Retrieved Successfully": {
                            "summary": "Event Retrieved Successfully",
                            "value": {
                                "code": 200,
                                "method": "GET",
                                "path": f"/api/v1/event/{EVENT_ID_EXAMPLE}",
                                "timestamp": "2026-12-10T10:30:00Z",
                                "details": {
                                    "message": ResponseMessages.RETRIEVED.value,
                                    "data": EVENT_EXAMPLE,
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
                            "summary": "The requested event was not found.",
                            "value": {
                                "code": 404,
                                "method": "GET",
                                "path": f"/api/v1/event/{EVENT_ID_EXAMPLE}",
                                "timestamp": "2026-12-10T10:30:00Z",
                                "details": {
                                    "message": ResponseMessages.RESOURCE_NOT_FOUND.value,
                                    "data": {
                                        "errors": f"Event with identifier '{EVENT_ID_EXAMPLE}' not found."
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
