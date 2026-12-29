"""Generate the Postman collection from FastAPI's OpenAPI document."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from ignite.bootstrap.app import create_app

ROOT = next(
    parent
    for parent in Path(__file__).resolve().parents
    if (parent / "pyproject.toml").is_file()
)
COLLECTION_PATH = ROOT / "docs" / "api" / "ignite.postman_collection.json"

VARIABLE_DEFAULTS = {
    "baseUrl": "http://127.0.0.1:8000",
    "token": "",
    "username": "ada",
    "channel_slug": "general",
    "thread_slug": "welcome-to-ignite",
    "ticket_id": "1",
    "source_id": "1",
    "run_id": "00000000-0000-4000-8000-000000000001",
    "role_id": "1",
    "permission_id": "1",
    "reply_id": "1",
    "limit": "100",
    "offset": "0",
}

FIELD_EXAMPLES = {
    "name": "Avery Support",
    "email": "agent@example.com",
    "password": "ChangeMe123!",
    "current_password": "ChangeMe123!",
    "new_password": "ChangeMe123!",
    "token": "replace-with-token",
    "title": "Example support request",
    "slug": "example-channel",
    "content": "Example content submitted from the Ignite Postman collection.",
    "body": "Example content submitted from the Ignite Postman collection.",
    "url": "https://example.com/knowledge",
    "description": "An example resource created from Postman.",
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
        "password": "ChangeMe123!",
    }
    if isinstance(string_format, str):
        return format_examples.get(string_format, "example")
    return "example"


def _schema_example(
    schema: dict[str, Any],
    components: dict[str, Any],
    field_name: str = "",
) -> Any:
    """Create a representative JSON value from an OpenAPI schema."""
    if "$ref" in schema:
        ref_name = schema["$ref"].rsplit("/", 1)[-1]
        return _schema_example(components.get(ref_name, {}), components)
    for union_key in ("anyOf", "oneOf", "allOf"):
        options = [
            option
            for option in schema.get(union_key, [])
            if option.get("type") != "null"
        ]
        if options:
            return _schema_example(options[0], components, field_name)
    if "example" in schema:
        return schema["example"]
    if "default" in schema:
        return schema["default"]
    if "enum" in schema:
        return schema["enum"][0]
    if schema.get("type") == "object" or "properties" in schema:
        return _schema_properties_example(schema, components)
    return _schema_scalar_example(schema, components, field_name)


def _postman_variable(name: str, value: str) -> dict[str, str]:
    """Return a Postman collection variable definition."""
    return {"key": name, "value": value, "type": "string"}


def _postman_request(
    path: str,
    method: str,
    operation: dict[str, Any],
    components: dict[str, Any],
) -> dict[str, Any]:
    """Convert one OpenAPI operation into a Postman request item."""
    parameters = operation.get("parameters", [])
    query_parameters = [
        parameter for parameter in parameters if parameter.get("in") == "query"
    ]
    rendered_path = re.sub(r"{([^}]+)}", r"{{\1}}", path)
    query_items = [
        {
            "key": parameter["name"],
            "value": f"{{{{{parameter['name']}}}}}",
            "description": parameter.get("description", ""),
        }
        for parameter in query_parameters
    ]
    query_string = "&".join(
        f"{item['key']}={item['value']}" for item in query_items
    )
    raw_url = f"{{{{baseUrl}}}}{rendered_path}"
    if query_string:
        raw_url = f"{raw_url}?{query_string}"

    request: dict[str, Any] = {
        "method": method.upper(),
        "header": [],
        "url": {
            "raw": raw_url,
            "host": ["{{baseUrl}}"],
            "path": rendered_path.strip("/").split("/"),
            "query": query_items,
        },
        "description": operation.get(
            "description",
            operation.get("summary", ""),
        ),
    }
    request_body = operation.get("requestBody", {})
    body_schema = (
        request_body.get("content", {})
        .get("application/json", {})
        .get("schema")
    )
    if body_schema:
        sample = _schema_example(body_schema, components.get("schemas", {}))
        request["header"].append(
            {"key": "Content-Type", "value": "application/json"},
        )
        request["body"] = {
            "mode": "raw",
            "raw": json.dumps(sample, indent=2),
            "options": {"raw": {"language": "json"}},
        }
    security = operation.get("security", [])
    if not security or any(not requirement for requirement in security):
        request["auth"] = {"type": "noauth"}

    item: dict[str, Any] = {
        "name": f"{method.upper()} {path}",
        "request": request,
        "response": [],
    }
    if path in {"/v1/login", "/v1/register"}:
        item["event"] = [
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
                        "}",
                    ],
                },
            },
        ]
    return item


def _generate_postman(spec: dict[str, Any]) -> dict[str, Any]:
    """Build a Postman v2.1 collection for every OpenAPI operation."""
    tags = {tag["name"]: tag["description"] for tag in spec.get("tags", [])}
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

    variables = dict(VARIABLE_DEFAULTS)
    for path_item in spec["paths"].values():
        for operation in path_item.values():
            for parameter in operation.get("parameters", []):
                name = parameter.get("name")
                if name and name not in variables:
                    variables[name] = "1"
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


def main() -> int:
    """Generate the checked-in Postman collection from FastAPI's schema."""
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
