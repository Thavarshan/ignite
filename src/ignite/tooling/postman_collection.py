"""Generate the Postman collection from FastAPI's OpenAPI document.

The collection is derived from runtime routes and request schemas.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, cast

from ignite.bootstrap.app import create_app

ROOT = next(
    parent
    for parent in Path(__file__).resolve().parents
    if (parent / "pyproject.toml").is_file()
)
COLLECTION_PATH = ROOT / "docs" / "api" / "ignite.postman_collection.json"
EMPTY_SAMPLE = ""
EXAMPLE_CREDENTIAL = "IgniteExample-2026!"
EXAMPLE_LINK_VALUE = "replace-with-token"

VARIABLE_DEFAULTS = {
    "baseUrl": "http://127.0.0.1:8000",
    "token": EMPTY_SAMPLE,
    "username": "ada-lovelace",
    "channel_slug": "general",
    "thread_slug": "hello-world",
    "ticket_id": "1",
    "source_id": "1",
    "run_id": "00000000-0000-4000-8000-000000000001",
    "role_id": "1",
    "permission_id": "1",
    "reply_id": "1",
    "limit": "100",
    "offset": "0",
    "status": "open",
    "priority": "normal",
    "search": "delivery",
    "idempotencyKey": EMPTY_SAMPLE,
}

FIELD_EXAMPLES = {
    "name": "Ada Lovelace",
    "email": "ada@example.com",
    "password": EXAMPLE_CREDENTIAL,
    "current_password": EXAMPLE_CREDENTIAL,
    "new_password": EXAMPLE_CREDENTIAL,
    "token": EXAMPLE_LINK_VALUE,
    "title": "Delayed delivery",
    "slug": "example-channel",
    "content": "# Refunds\nRefunds are available within 30 days.",
    "body": "My order has not arrived.",
    "url": "https://example.com/knowledge",
    "description": "An example resource created from Postman.",
}

BODY_EXAMPLES = {
    ("post", "/v1/register"): {
        "name": "Ada Lovelace",
        "email": "ada@example.com",
        "password": EXAMPLE_CREDENTIAL,
    },
    ("post", "/v1/login"): {
        "email": "ada@example.com",
        "password": EXAMPLE_CREDENTIAL,
    },
    ("post", "/v1/password/forgot"): {"email": "ada@example.com"},
    ("post", "/v1/password/reset"): {
        "token": EXAMPLE_LINK_VALUE,
        "password": EXAMPLE_CREDENTIAL,
    },
    ("post", "/v1/password/setup"): {
        "token": EXAMPLE_LINK_VALUE,
        "password": EXAMPLE_CREDENTIAL,
    },
    ("put", "/v1/knowledge/base"): {
        "name": "Support knowledge",
        "description": (
            "Approved product and policy material for support answers."
        ),
    },
    ("post", "/v1/knowledge/sources"): {
        "name": "Refund policy",
        "source_type": "manual",
        "content_type": "text/markdown",
        "content": "# Refunds\nRefunds are available within 30 days.",
    },
    ("put", "/v1/knowledge/sources/{source_id}"): {
        "name": "Updated source title",
    },
    ("post", "/v1/workflows/runs"): {
        "prompt": "Summarize Ignite in one sentence.",
    },
    ("post", "/v1/users"): {
        "name": "Ada Lovelace",
        "email": "ada@example.com",
    },
    ("put", "/v1/users/{username}"): {"name": "Ada Lovelace"},
    ("put", "/v1/users/{username}/roles"): {"role_ids": [1]},
    ("post", "/v1/roles"): {
        "name": "Editor",
        "description": "Can edit content",
    },
    ("put", "/v1/roles/{role_id}"): {
        "description": "Can manage content",
    },
    ("put", "/v1/roles/{role_id}/permissions"): {
        "permission_ids": [1],
    },
    ("post", "/v1/permissions"): {
        "name": "users:read",
        "description": "Can read users",
    },
    ("put", "/v1/permissions/{permission_id}"): {
        "description": "Updated permission description",
    },
    ("post", "/v1/channels"): {
        "name": "General",
        "description": "General discussion",
    },
    ("put", "/v1/channels/{channel_slug}"): {
        "description": "Updated discussion channel",
    },
    ("post", "/v1/channels/{channel_slug}/threads"): {
        "title": "Hello world",
        "body": "Opening post",
    },
    ("put", "/v1/threads/{thread_slug}"): {
        "body": "Updated opening post",
    },
    ("post", "/v1/tickets"): {
        "title": "Delayed delivery",
        "body": "My order has not arrived.",
        "category": "shipping",
    },
    ("patch", "/v1/tickets/{ticket_id}"): {"priority": "high"},
    ("post", "/v1/tickets/{ticket_id}/messages"): {
        "body": "I have checked the tracking details.",
    },
    ("post", "/v1/threads/{thread_slug}/replies"): {
        "body": "First reply",
    },
    ("put", "/v1/replies/{reply_id}"): {"body": "Updated reply"},
}

QUERY_EXAMPLES = {
    "search": "delivery",
    "status": "open",
    "priority": "normal",
}


def _schema_properties_example(
    schema: dict[str, Any],
    components: dict[str, Any],
) -> Any:
    """Create a representative object containing its required fields."""
    required = schema.get("required", [])
    return {
        name: _schema_example(property_schema, components, name)
        for name, property_schema in schema.get("properties", {}).items()
        if name in required
    }


def _schema_scalar_example(
    schema: dict[str, Any],
    components: dict[str, Any],
    field_name: str,
) -> Any:
    """Build an example for scalar or array values."""
    if schema.get("type") == "array":
        return [_schema_example(schema.get("items", {}), components)]
    if field_name in FIELD_EXAMPLES:
        return FIELD_EXAMPLES[field_name]
    if schema.get("type") == "integer":
        return 1
    if schema.get("type") == "number":
        return 1.0
    if schema.get("type") == "boolean":
        return True
    string_format = schema.get("format")
    format_examples = {
        "date-time": "2026-01-01T12:00:00Z",
        "uuid": "00000000-0000-4000-8000-000000000001",
        "email": "agent@example.com",
        "password": EXAMPLE_CREDENTIAL,
    }
    if isinstance(string_format, str):
        return format_examples.get(string_format, "example")
    return "example"


def _schema_expansion(
    schema: dict[str, Any],
    components: dict[str, Any],
) -> dict[str, Any] | None:
    """Return the referenced or selected non-null schema, if present."""
    if "$ref" in schema:
        ref_name = schema["$ref"].rsplit("/", 1)[-1]
        return cast("dict[str, Any]", components.get(ref_name, {}))
    for union_key in ("anyOf", "oneOf", "allOf"):
        options = [
            option
            for option in schema.get(union_key, [])
            if option.get("type") != "null"
        ]
        if options:
            return cast("dict[str, Any]", options[0])
    return None


def _schema_value(
    schema: dict[str, Any],
    components: dict[str, Any],
    field_name: str,
) -> Any:
    """Create an example from a schema without references or unions."""
    if "example" in schema:
        return schema["example"]
    if "default" in schema:
        return schema["default"]
    if "enum" in schema:
        return schema["enum"][0]
    if schema.get("type") == "object" or "properties" in schema:
        return _schema_properties_example(schema, components)
    return _schema_scalar_example(schema, components, field_name)


def _schema_example(
    schema: dict[str, Any],
    components: dict[str, Any],
    field_name: str = "",
) -> Any:
    """Create a representative JSON value from an OpenAPI schema."""
    expansion = _schema_expansion(schema, components)
    if expansion is not None:
        return _schema_example(expansion, components, field_name)
    return _schema_value(schema, components, field_name)


def _resolved_schema(
    schema: dict[str, Any],
    components: dict[str, Any],
) -> dict[str, Any]:
    """Resolve references and nullable unions to their useful schema."""
    if "$ref" in schema:
        name = schema["$ref"].rsplit("/", 1)[-1]
        return _resolved_schema(components.get(name, {}), components)
    for union_key in ("anyOf", "oneOf"):
        options = [
            option
            for option in schema.get(union_key, [])
            if option.get("type") != "null"
        ]
        if options:
            return _resolved_schema(options[0], components)
    return schema


def _query_value(
    parameter: dict[str, Any],
    components: dict[str, Any],
) -> str:
    """Choose a query default valid for its OpenAPI schema."""
    schema = _resolved_schema(parameter.get("schema", {}), components)
    if "default" in schema:
        return str(schema["default"])
    enum_values = schema.get("enum", [])
    preferred = QUERY_EXAMPLES.get(parameter["name"])
    if preferred in enum_values:
        return str(preferred)
    if enum_values:
        return str(enum_values[0])
    return QUERY_EXAMPLES.get(parameter["name"], "example")


def _postman_variable(name: str, value: str) -> dict[str, str]:
    """Return a Postman collection variable definition."""
    return {"key": name, "value": value, "type": "string"}


def _parameter_variable_name(parameter: dict[str, Any]) -> str:
    """Create a readable Postman variable name for an OpenAPI parameter."""
    name = str(parameter["name"])
    if parameter.get("in") != "header":
        return name
    parts = name.replace("_", "-").split("-")
    return parts[0].lower() + "".join(part.title() for part in parts[1:])


def _postman_url(path: str, parameters: list[dict[str, Any]]) -> dict[str, Any]:
    """Build Postman's URL from an OpenAPI path and parameters."""
    rendered_path = re.sub(r"{([^}]+)}", r"{{\1}}", path)
    query_items: list[dict[str, Any]] = []
    enabled_query_items: list[dict[str, Any]] = []
    for parameter in parameters:
        if parameter.get("in") != "query":
            continue
        schema = parameter.get("schema", {})
        query_item = {
            "key": parameter["name"],
            "value": f"{{{{{parameter['name']}}}}}",
            "description": parameter.get("description", ""),
        }
        if not parameter.get("required", False) and "default" not in schema:
            query_item["disabled"] = True
        else:
            enabled_query_items.append(query_item)
        query_items.append(query_item)
    query_string = "&".join(
        f"{item['key']}={item['value']}" for item in enabled_query_items
    )
    raw_url = f"{{{{baseUrl}}}}{rendered_path}"
    if query_string:
        raw_url = f"{raw_url}?{query_string}"

    return {
        "raw": raw_url,
        "host": ["{{baseUrl}}"],
        "path": rendered_path.strip("/").split("/"),
        "query": query_items,
    }


def _postman_header(parameter: dict[str, Any]) -> dict[str, Any]:
    """Convert one OpenAPI header parameter to Postman format."""
    header = {
        "key": parameter["name"],
        "value": f"{{{{{_parameter_variable_name(parameter)}}}}}",
        "description": parameter.get("description", ""),
    }
    if not parameter.get("required", False) and "default" not in (
        parameter.get("schema", {})
    ):
        header["disabled"] = True
    return header


def _postman_headers(parameters: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert OpenAPI header parameters to Postman format."""
    return [
        _postman_header(parameter)
        for parameter in parameters
        if parameter.get("in") == "header"
    ]


def _postman_body(
    method: str,
    path: str,
    operation: dict[str, Any],
    components: dict[str, Any],
) -> dict[str, Any]:
    """Build an optional Postman JSON body from an OpenAPI operation."""
    request_body = operation.get("requestBody", {})
    body_schema = (
        request_body.get("content", {})
        .get("application/json", {})
        .get("schema")
    )
    if not body_schema:
        return {}
    sample = BODY_EXAMPLES.get(
        (method, path),
        _schema_example(body_schema, components.get("schemas", {})),
    )
    return {
        "body": {
            "mode": "raw",
            "raw": json.dumps(sample, indent=2),
            "options": {"raw": {"language": "json"}},
        },
        "content_type": {"key": "Content-Type", "value": "application/json"},
    }


def _request_description(operation: dict[str, Any]) -> str:
    """Remove generated docstring parameter sections from descriptions."""
    description = re.split(
        r"\n\n(?:Args|Parameters|Returns|Raises):\n",
        operation.get("description", ""),
        maxsplit=1,
    )[0]
    return description or operation.get("summary", "")


def _request_event(path: str) -> list[dict[str, Any]] | None:
    """Capture login or registration credentials for later requests."""
    if path not in {"/v1/login", "/v1/register"}:
        return None
    return [
        {
            "listen": "test",
            "script": {
                "type": "text/javascript",
                "exec": [
                    (
                        "if (pm.response.code === 200 || "
                        "pm.response.code === 201) {"
                    ),
                    "  const body = pm.response.json();",
                    (
                        "  if (body.token) "
                        "pm.collectionVariables.set('token', body.token);"
                    ),
                    (
                        "  if (body.user && body.user.username) "
                        "pm.collectionVariables.set('username', "
                        "body.user.username);"
                    ),
                    "}",
                ],
            },
        },
    ]


def _postman_request(
    path: str,
    method: str,
    operation: dict[str, Any],
    components: dict[str, Any],
) -> dict[str, Any]:
    """Convert one OpenAPI operation into a Postman request item."""
    parameters = operation.get("parameters", [])
    body = _postman_body(method, path, operation, components)
    headers = _postman_headers(parameters)
    request: dict[str, Any] = {
        "method": method.upper(),
        "header": headers,
        "url": _postman_url(path, parameters),
        "description": _request_description(operation),
    }
    if body:
        request["body"] = body["body"]
        headers.append(body["content_type"])
    if not operation.get("security", []):
        request["auth"] = {"type": "noauth"}

    item: dict[str, Any] = {
        "name": f"{method.upper()} {path}",
        "request": request,
        "response": [],
    }
    event = _request_event(path)
    if event:
        item["event"] = event
    return item


def _postman_folders(
    spec: dict[str, Any],
    tags: dict[str, str],
) -> dict[str, list[dict[str, Any]]]:
    """Group generated request items under their OpenAPI tags."""
    folders: dict[str, list[dict[str, Any]]] = {name: [] for name in tags}
    for path, path_item in spec["paths"].items():
        for method, operation in path_item.items():
            if method not in {"get", "post", "put", "patch", "delete"}:
                continue
            tag = operation.get("tags", ["API"])[0]
            folders.setdefault(tag, []).append(
                _postman_request(
                    path,
                    method,
                    operation,
                    spec.get("components", {}),
                ),
            )
    return folders


def _postman_variables(spec: dict[str, Any]) -> dict[str, str]:
    """Collect collection variables for all OpenAPI parameters."""
    variables = dict(VARIABLE_DEFAULTS)
    for path_item in spec["paths"].values():
        for operation in path_item.values():
            for parameter in operation.get("parameters", []):
                name = parameter.get("name")
                variable_name = _parameter_variable_name(parameter)
                if name and variable_name not in variables:
                    if parameter.get("in") == "query":
                        variables[variable_name] = _query_value(
                            parameter,
                            spec.get("components", {}).get("schemas", {}),
                        )
                    else:
                        variables[variable_name] = "1"
    return variables


def _postman_collection_document(
    tags: dict[str, str],
    folders: dict[str, list[dict[str, Any]]],
    variables: dict[str, str],
) -> dict[str, Any]:
    """Assemble the final Postman v2.1 collection document."""
    return {
        "info": {
            "_postman_id": "b1a9b61d-4324-4d4b-90b9a9c2b7e1",
            "name": "Ignite API",
            "description": (
                "Ignite v1 API collection generated from FastAPI's "
                "/openapi.json document. Set baseUrl to your API origin. "
                "Authenticate with Login; its test script stores the "
                "returned bearer token."
            ),
            "schema": (
                "https://schema.getpostman.com/json/collection/v2.1.0/"
                "collection.json"
            ),
        },
        "auth": {
            "type": "bearer",
            "bearer": [
                {"key": "token", "value": "{{token}}", "type": "string"},
            ],
        },
        "variable": [
            _postman_variable(name, value) for name, value in variables.items()
        ],
        "item": [
            {
                "name": tag,
                "description": tags.get(tag, ""),
                "item": items,
            }
            for tag, items in folders.items()
            if items
        ],
    }


def _generate_postman(spec: dict[str, Any]) -> dict[str, Any]:
    """Build a Postman v2.1 collection for every OpenAPI operation."""
    tags = {tag["name"]: tag["description"] for tag in spec.get("tags", [])}
    folders = _postman_folders(spec, tags)
    variables = _postman_variables(spec)
    return _postman_collection_document(tags, folders, variables)


def main() -> int:
    """Generate the checked-in Postman collection from FastAPI's schema.

    The generated document is the API docs' downloadable collection.
    """
    spec = create_app().openapi()
    collection = _generate_postman(spec)
    COLLECTION_PATH.write_text(
        json.dumps(collection, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    operation_count = sum(
        method in {"get", "post", "put", "patch", "delete"}
        for path_item in spec["paths"].values()
        for method in path_item
    )
    print(f"Generated {COLLECTION_PATH.relative_to(ROOT)}")
    print(f"Documented {operation_count} operations")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
