"""Ignite's OpenAPI metadata and shared HTTP error contract.

FastAPI generates the document; this module adds Ignite-specific semantics.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from fastapi import FastAPI

TAG_DESCRIPTIONS = {
    "Authentication": (
        "Register, sign in, inspect the current user, and sign out."
    ),
    "Passwords": (
        "Request password recovery and complete password setup or reset."
    ),
    "Users": "Manage user profiles, invitations, and activity.",
    "Access Control": "Manage roles, permissions, and user role assignments.",
    "Forum": "Manage channels, threads, and replies.",
    "Tickets": (
        "Create and manage support tickets, messages, and status history."
    ),
    "Knowledge Base": "Manage knowledge base metadata, sources, and documents.",
    "AI & Workflows": "Inspect models and submit or manage workflow runs.",
    "Health": "Check application and database readiness.",
}

PUBLIC_OPERATIONS = {
    ("/v1/register", "post"),
    ("/v1/login", "post"),
    ("/v1/password/forgot", "post"),
    ("/v1/password/reset", "post"),
    ("/v1/password/setup", "post"),
}


def _tag_for(path: str) -> str:
    """Return the API section name for a path."""
    if path in {"/health", "/up"}:
        return "Health"
    if path in {"/v1/register", "/v1/login", "/v1/logout", "/v1/me"}:
        return "Authentication"
    if path.startswith("/v1/users/") and (
        "/roles" in path or "/permissions" in path
    ):
        return "Access Control"
    path_tags = (
        (("/v1/password/",), "Passwords"),
        (("/v1/roles", "/v1/permissions"), "Access Control"),
        (("/v1/users",), "Users"),
        (("/v1/channels", "/v1/threads", "/v1/replies"), "Forum"),
        (("/v1/tickets",), "Tickets"),
        (("/v1/knowledge",), "Knowledge Base"),
    )
    return next(
        (tag for prefixes, tag in path_tags if path.startswith(prefixes)),
        "AI & Workflows",
    )


def _error_response(description: str) -> dict[str, Any]:
    """Build an Ignite JSON error response."""
    return {
        "description": description,
        "content": {
            "application/json": {
                "schema": {"$ref": "#/components/schemas/ApiError"},
            },
        },
    }


def _configure_metadata(spec: dict[str, Any]) -> None:
    """Install Ignite-wide metadata, security schemes, and error schemas."""
    spec["info"]["description"] = (
        "Ignite's version 1 JSON API. Protected operations use bearer tokens "
        "returned by registration or login. Collections are wrapped in a "
        "`data` array; errors use the shared `code`, `message`, and optional "
        "`errors` envelope. See the API guide at "
        "https://thavarshan.github.io/ignite/api/ for domain behavior."
    )
    spec["servers"] = [
        {
            "url": "http://127.0.0.1:8000",
            "description": "Local development server",
        },
    ]
    spec["tags"] = [
        {"name": name, "description": description}
        for name, description in TAG_DESCRIPTIONS.items()
    ]
    components = spec.setdefault("components", {})
    components.setdefault("securitySchemes", {})["BearerAuth"] = {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
        "description": (
            "Access token returned by POST /v1/login or /v1/register."
        ),
    }
    components.setdefault("schemas", {})["ApiError"] = {
        "type": "object",
        "required": ["code", "message"],
        "properties": {
            "code": {
                "type": "string",
                "description": "Stable machine-readable error identifier.",
                "example": "validation_error",
            },
            "message": {
                "type": "string",
                "description": "Human-readable error summary.",
                "example": "The request payload is invalid.",
            },
            "errors": {
                "type": "object",
                "description": (
                    "Optional field name to validation messages map."
                ),
                "additionalProperties": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "example": {"email": ["Invalid email address."]},
            },
        },
    }


def _configure_security(
    operation: dict[str, Any],
    path: str,
    method: str,
) -> None:
    """Attach bearer security to a public, optional, or protected operation."""
    if (path, method) in PUBLIC_OPERATIONS:
        operation["security"] = (
            [{"BearerAuth": []}, {}] if path == "/v1/register" else []
        )
        return
    if not path.startswith("/v1/"):
        operation["security"] = []
        return
    operation["security"] = [{"BearerAuth": []}]
    operation["responses"].setdefault(
        "401",
        _error_response("Authentication is required."),
    )
    operation["responses"].setdefault(
        "403",
        _error_response("The authenticated user is not authorized."),
    )


def _configure_common_responses(operation: dict[str, Any]) -> None:
    """Add shared validation and content-negotiation responses."""
    operation["responses"]["422"] = _error_response(
        "Request validation or a domain rule failed.",
    )
    operation["responses"].setdefault(
        "406",
        _error_response("The client did not accept a JSON response."),
    )
    operation["responses"].setdefault(
        "415",
        _error_response("The request body must use a JSON content type."),
    )


def _configure_special_responses(
    operation: dict[str, Any],
    path: str,
    method: str,
) -> None:
    """Add resource, throttle, health, and server error responses."""
    if "{" in path:
        operation["responses"].setdefault(
            "404",
            _error_response("The requested resource was not found."),
        )
    if method in {"post", "put", "patch", "delete"} and path != "/v1/logout":
        operation["responses"].setdefault(
            "429",
            _error_response("The request rate limit was exceeded."),
        )
        operation["responses"].setdefault(
            "409",
            _error_response(
                "The request conflicts with the current resource state.",
            ),
        )
    if path in {"/health", "/up"}:
        operation["responses"].setdefault(
            "503",
            _error_response("The application dependency is unavailable."),
        )
    operation["responses"].setdefault(
        "500",
        _error_response("An unexpected server error occurred."),
    )


def _document_operation(
    operation: dict[str, Any],
    path: str,
    method: str,
) -> None:
    """Apply Ignite metadata and error contracts to one operation."""
    operation["tags"] = [_tag_for(path)]
    _configure_common_responses(operation)
    _configure_security(operation, path, method)
    _configure_special_responses(operation, path, method)


def _document_openapi(spec: dict[str, Any]) -> dict[str, Any]:
    """Add shared Ignite metadata, security and error contracts."""
    _configure_metadata(spec)
    for path, path_item in spec["paths"].items():
        for method, operation in path_item.items():
            if method not in {"get", "post", "put", "patch", "delete"}:
                continue
            _document_operation(operation, path, method)
    return spec


def configure_openapi(app: FastAPI) -> None:
    """Customize FastAPI's generated schema in place.

    FastAPI remains responsible for discovering routes and Pydantic schemas.
    This adds the framework details Ignite handles outside those annotations.
    """
    app.openapi_schema = _document_openapi(app.openapi())
