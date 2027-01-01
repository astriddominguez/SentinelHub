from http import HTTPStatus
from typing import Any

from app.modules.incident.domain.enums import IncidentStatus
from app.modules.incident.presentation.schemas import GetAllResponse, GetResponse
from app.modules.shared.domain.enums import ResponseMessages
from app.modules.shared.presentation.schemas import StandardResponse

INCIDENT_ID_EXAMPLE = "5d1c2b3a-4e5f-4a6b-9c7d-0e1f2a3b4c5d"
ALERT_ID_EXAMPLE = "87c0e16d-8068-4495-86d8-96f2412dfb6a"
OTHER_INCIDENT_ID_EXAMPLE = "6e2d3c4b-5f6a-4b7c-8d9e-1f2a3b4c5d6e"

INCIDENT_EXAMPLE: dict[str, Any] = {
    "id": INCIDENT_ID_EXAMPLE,
    "created_at": "2026-12-22T10:00:00.000000Z",
    "updated_at": "2026-12-22T10:00:00.000000Z",
    "title": "Brute force against jdoe",
    "description": "Several failed logins followed by a success from a new IP.",
    "status": IncidentStatus.OPEN.value,
    "created_by": "3f1e018a-9ed6-494b-90af-d7590b6621e1",
}

PAGINATION_EXAMPLE: dict[str, Any] = {
    "total": 1,
    "page": 1,
    "limit": 20,
    "total_pages": 1,
    "has_next": False,
    "has_prev": False,
}


def _example(
    summary: str, code: int, method: str, path: str, message: str, data: Any
) -> dict[str, Any]:
    # Every response is wrapped by ResponseFormattingMiddleware
    return {
        "summary": summary,
        "value": {
            "code": code,
            "method": method,
            "path": path,
            "timestamp": "2026-12-22T10:00:00Z",
            "details": {"message": message, "data": data},
        },
    }


def _response(
    description: str, examples: dict[str, dict[str, Any]], model: Any = StandardResponse
) -> dict[str, Any]:
    return {
        "model": model,
        "description": description,
        "content": {"application/json": {"examples": examples}},
    }


# MODULE DOCS
router_docs: dict[str, Any] = {
    "prefix": "/api/v1/incident",
    "tags": ["Incident"],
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
                                "path": "/api/v1/incident",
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
                                "path": "/api/v1/incident",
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
                                "path": "/api/v1/incident",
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
                                "path": "/api/v1/incident",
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
                                "path": "/api/v1/incident",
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
                                "path": "/api/v1/incident",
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
                                "path": "/api/v1/incident",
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
                                "path": "/api/v1/incident",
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


create_docs: dict[str, Any] = {
    "summary": "Endpoint to create an incident and group alerts into it.",
    "description": (
        "Create an incident and, optionally, group alerts into it. An alert belongs to "
        "one incident at most: if any of them already belongs to another incident the "
        "request is rejected with 409, and an unknown alert with 422. The incident, the "
        "alerts and their audit log entries are saved in one transaction: if anything "
        "fails, nothing is saved. Requires an authenticated session with the analyst or "
        "admin role: viewers receive 403."
    ),
    "response_description": "The response contains the created incident.",
    "status_code": HTTPStatus.CREATED,
    "response_model": GetResponse,
    "include_in_schema": True,
    "responses": {
        201: _response(
            "Successful Response",
            {
                "Incident Created Successfully": _example(
                    "Incident Created Successfully",
                    201,
                    "POST",
                    "/api/v1/incident",
                    ResponseMessages.CREATED.value,
                    INCIDENT_EXAMPLE,
                )
            },
            model=GetResponse,
        ),
        409: _response(
            "Conflict",
            {
                "Alert In Another Incident": _example(
                    "An alert already belongs to another incident.",
                    409,
                    "POST",
                    "/api/v1/incident",
                    ResponseMessages.STATE_CONFLICT.value,
                    {
                        "errors": [
                            f"Alert already belongs to incident '{OTHER_INCIDENT_ID_EXAMPLE}'."
                        ]
                    },
                )
            },
        ),
        422: _response(
            "Unprocessable Entity",
            {
                "Alert Not Found": _example(
                    "An alert of alert_ids doesn't exist.",
                    422,
                    "POST",
                    "/api/v1/incident",
                    ResponseMessages.VALIDATION_ERROR.value,
                    {
                        "errors": [
                            f"Alert with identifier '{ALERT_ID_EXAMPLE}' not found."
                        ]
                    },
                )
            },
        ),
    },
}

get_all_docs: dict[str, Any] = {
    "summary": "Endpoint to retrieve incidents, filtered and paginated.",
    "description": (
        "Retrieve the stored incidents, paginated and sorted by creation date. They can "
        "be filtered by status. Requires an authenticated session with any role (viewer, "
        "analyst or admin): unauthenticated clients receive 401."
    ),
    "response_description": "The response contains a page of incidents and the pagination metadata.",
    "status_code": HTTPStatus.OK,
    "response_model": GetAllResponse,
    "include_in_schema": True,
    "responses": {
        200: _response(
            "Successful Response",
            {
                "Incidents Retrieved Successfully": _example(
                    "Incidents Retrieved Successfully",
                    200,
                    "GET",
                    "/api/v1/incident",
                    ResponseMessages.RETRIEVED.value,
                    {"incidents": [INCIDENT_EXAMPLE], "pagination": PAGINATION_EXAMPLE},
                )
            },
            model=GetAllResponse,
        ),
    },
}

get_docs: dict[str, Any] = {
    "summary": "Endpoint to retrieve a single incident by its identifier.",
    "description": (
        "Retrieve all stored data of a single incident by its identifier. Requires an "
        "authenticated session with any role (viewer, analyst or admin): "
        "unauthenticated clients receive 401."
    ),
    "response_description": "The response contains all stored data of the incident.",
    "status_code": HTTPStatus.OK,
    "response_model": GetResponse,
    "include_in_schema": True,
    "responses": {
        200: _response(
            "Successful Response",
            {
                "Incident Retrieved Successfully": _example(
                    "Incident Retrieved Successfully",
                    200,
                    "GET",
                    f"/api/v1/incident/{INCIDENT_ID_EXAMPLE}",
                    ResponseMessages.RETRIEVED.value,
                    INCIDENT_EXAMPLE,
                )
            },
            model=GetResponse,
        ),
        404: _response(
            "Not Found",
            {
                "Incident Not Found": _example(
                    "The incident doesn't exist.",
                    404,
                    "GET",
                    f"/api/v1/incident/{INCIDENT_ID_EXAMPLE}",
                    ResponseMessages.RESOURCE_NOT_FOUND.value,
                    {
                        "errors": f"Incident with identifier '{INCIDENT_ID_EXAMPLE}' not found."
                    },
                )
            },
        ),
    },
}
