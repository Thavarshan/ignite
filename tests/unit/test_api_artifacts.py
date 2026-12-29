"""Tests for the checked-in API reference artifacts."""

# pyright: reportPrivateUsage=false

import json
import re
from pathlib import Path
from typing import Any, cast

import pytest

from ignite.bootstrap.app import create_app
from ignite.tooling import postman_collection

ROOT = Path(__file__).resolve().parents[2]
POSTMAN_PATH = ROOT / "docs" / "api" / "ignite.postman_collection.json"
HTTP_METHODS = {"get", "post", "put", "patch", "delete"}


def _read_json(path: Path) -> dict[str, Any]:
    """Read a checked-in JSON artifact."""
    return cast(
        "dict[str, Any]",
        json.loads(path.read_text(encoding="utf-8")),
    )


def test_runtime_openapi_has_ignite_security_and_error_contracts() -> None:
    """Document FastAPI routes with Ignite's bearer auth and error envelope."""
    spec = create_app().openapi()

    assert spec["openapi"] == "3.1.0"
    assert spec["info"]["version"] == "0.3.0"
    assert spec["components"]["securitySchemes"]["BearerAuth"]["scheme"] == (
        "bearer"
    )
    assert spec["components"]["schemas"]["ApiError"]["required"] == [
        "code",
        "message",
    ]
    assert spec["paths"]["/v1/me"]["get"]["security"] == [
        {"BearerAuth": []},
    ]
    assert spec["paths"]["/health"]["get"]["responses"]["503"]


def test_api_index_operation_paths_match_runtime_openapi() -> None:
    """Keep the endpoint summary complete and aligned with the live schema."""
    spec = create_app().openapi()
    index = (ROOT / "docs" / "api" / "index.md").read_text(encoding="utf-8")
    documented = {
        (method, path): auth
        for method, path, auth in re.findall(
            r"^\| `([A-Z]+)` \| `([^`]+)` \| (Yes|No|Optional) \|",
            index,
            flags=re.MULTILINE,
        )
    }
    operations = {
        (method.upper(), path): operation
        for path, path_item in spec["paths"].items()
        for method, operation in path_item.items()
        if method in HTTP_METHODS
    }

    assert documented.keys() == operations.keys()
    for endpoint, operation in operations.items():
        security = operation.get("security", [])
        expected_auth = (
            "No"
            if not security
            else "Optional"
            if any(not requirement for requirement in security)
            else "Yes"
        )
        assert documented[endpoint] == expected_auth


def test_postman_collection_covers_every_openapi_operation() -> None:
    """Keep one Postman request for each FastAPI-generated operation."""
    spec = create_app().openapi()
    collection = _read_json(POSTMAN_PATH)
    documented = {
        (method.upper(), path)
        for path, item in spec["paths"].items()
        for method in item
        if method in HTTP_METHODS
    }
    requests = {
        tuple(item["name"].split(" ", 1))
        for folder in collection["item"]
        for item in folder["item"]
    }

    assert collection["info"]["schema"].endswith("collection.json")
    assert requests == documented


def test_postman_generator_matches_the_checked_in_collection() -> None:
    """Regenerate the Postman document from FastAPI's runtime schema."""
    generated = postman_collection._generate_postman(create_app().openapi())
    assert generated == _read_json(POSTMAN_PATH)


def test_postman_schema_examples_handle_openapi_schema_shapes() -> None:
    """Build sample values from references, unions, and scalar formats."""
    components = {
        "RequiredObject": {
            "type": "object",
            "required": ["id"],
            "properties": {"id": {"type": "integer"}},
        },
        "DefaultedLimit": {"type": "integer", "default": 25},
    }

    assert postman_collection._schema_example(
        {"$ref": "#/components/schemas/RequiredObject"},
        components,
    ) == {"id": 1}
    assert (
        postman_collection._schema_example(
            {
                "anyOf": [
                    {"type": "null"},
                    {"type": "string", "enum": ["valid"]},
                ]
            },
            components,
        )
        == "valid"
    )
    assert (
        postman_collection._schema_example(
            {"oneOf": [{"type": "string", "example": "one"}]},
            components,
        )
        == "one"
    )
    assert (
        postman_collection._schema_example(
            {"allOf": [{"type": "string", "default": "all"}]},
            components,
        )
        == "all"
    )
    assert postman_collection._schema_example({"example": "sample"}, {}) == (
        "sample"
    )
    assert postman_collection._schema_example({"default": 3}, {}) == 3
    assert (
        postman_collection._schema_example({"enum": ["first"]}, {}) == "first"
    )
    assert postman_collection._schema_example(
        {
            "type": "object",
            "required": ["name"],
            "properties": {
                "name": {"type": "string"},
                "skip": {"type": "string"},
            },
        },
        {},
    ) == {"name": "Ada Lovelace"}
    assert postman_collection._schema_example(
        {"type": "array", "items": {"type": "integer"}},
        {},
    ) == [1]
    assert postman_collection._schema_example({"type": "integer"}, {}) == 1
    assert postman_collection._schema_example({"type": "number"}, {}) == 1.0
    assert postman_collection._schema_example({"type": "boolean"}, {}) is True
    assert (
        postman_collection._schema_example(
            {"type": "string", "format": "email"},
            {},
        )
        == "agent@example.com"
    )
    assert (
        postman_collection._schema_example(
            {"type": "string", "format": "unknown"},
            {},
        )
        == "example"
    )
    assert (
        postman_collection._schema_example({"type": "string"}, {}) == "example"
    )
    assert (
        postman_collection._schema_example(
            {"type": "string"},
            {},
            "body",
        )
        == "My order has not arrived."
    )


def test_postman_parameter_helpers_choose_defaults_and_headers() -> None:
    """Resolve query defaults and render optional or required headers."""
    components = {
        "DefaultedLimit": {"type": "integer", "default": 25},
    }
    assert (
        postman_collection._query_value(
            {
                "name": "limit",
                "schema": {"$ref": "#/components/schemas/DefaultedLimit"},
            },
            components,
        )
        == "25"
    )
    assert (
        postman_collection._query_value(
            {"name": "status", "schema": {"enum": ["open", "closed"]}},
            {},
        )
        == "open"
    )
    assert (
        postman_collection._query_value(
            {"name": "other", "schema": {"enum": ["first", "second"]}},
            {},
        )
        == "first"
    )
    assert (
        postman_collection._query_value(
            {"name": "other", "schema": {"type": "string"}},
            {},
        )
        == "example"
    )
    assert (
        postman_collection._parameter_variable_name(
            {"name": "Idempotency-Key", "in": "header"},
        )
        == "idempotencyKey"
    )
    assert postman_collection._postman_header(
        {"name": "X-Required", "in": "header", "required": True},
    ) == {
        "key": "X-Required",
        "value": "{{xRequired}}",
        "description": "",
    }


def test_postman_generation_handles_unusual_parameter_and_method_cases() -> (
    None
):
    """Default unknown parameters and ignore non-operation path fields."""
    spec: dict[str, Any] = {
        "paths": {
            "/example/{item_id}": {
                "get": {
                    "tags": ["Example"],
                    "parameters": [
                        {
                            "name": "new_filter",
                            "in": "query",
                            "schema": {"type": "string", "enum": ["first"]},
                        },
                        {"name": "item_id", "in": "path"},
                    ],
                },
                "options": {},
            },
        },
    }
    assert postman_collection._postman_variables(spec) == {
        **postman_collection.VARIABLE_DEFAULTS,
        "new_filter": "first",
        "item_id": "1",
    }
    assert list(
        postman_collection._postman_folders(spec, {"Example": ""})["Example"]
    ) == [
        postman_collection._postman_request(
            "/example/{item_id}",
            "get",
            spec["paths"]["/example/{item_id}"]["get"],
            {},
        ),
    ]


def test_postman_tooling_writes_the_generated_collection(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Write generator output to its configured artifact path."""
    output = tmp_path / "collection.json"
    monkeypatch.setattr(postman_collection, "COLLECTION_PATH", output)
    monkeypatch.setattr(postman_collection, "ROOT", tmp_path)

    assert postman_collection.main() == 0
    assert _read_json(output) == postman_collection._generate_postman(
        create_app().openapi(),
    )


def test_postman_collection_preserves_openapi_parameters_and_auth() -> None:
    """Carry query/header parameters and security choices into Postman."""
    spec = create_app().openapi()
    collection = _read_json(POSTMAN_PATH)
    requests = {
        item["name"]: item
        for folder in collection["item"]
        for item in folder["item"]
    }

    assert collection["auth"]["type"] == "bearer"
    for path, path_item in spec["paths"].items():
        for method, operation in path_item.items():
            if method not in HTTP_METHODS:
                continue
            request = requests[f"{method.upper()} {path}"]["request"]
            parameters = operation.get("parameters", [])
            expected_query = {
                parameter["name"]
                for parameter in parameters
                if parameter.get("in") == "query"
            }
            expected_headers = {
                parameter["name"]
                for parameter in parameters
                if parameter.get("in") == "header"
            }
            expected_path = re.sub(r"{([^}]+)}", r"{{\1}}", path)
            actual_query = {
                parameter["key"] for parameter in request["url"]["query"]
            }
            actual_headers = {header["key"] for header in request["header"]}

            assert actual_query == expected_query
            assert expected_headers <= actual_headers
            assert request["url"]["path"] == expected_path.strip("/").split("/")
            assert request["url"]["raw"].startswith(
                "{{baseUrl}}" + expected_path,
            )
            if operation.get("security") == []:
                assert request.get("auth") == {"type": "noauth"}
            else:
                assert request.get("auth") != {"type": "noauth"}

    workflow = requests["POST /v1/workflows/runs"]["request"]
    idempotency = next(
        header
        for header in workflow["header"]
        if header["key"] == "Idempotency-Key"
    )
    assert idempotency["disabled"] is True
    assert idempotency["value"] == "{{idempotencyKey}}"
    assert "idempotencyKey" in {
        variable["key"] for variable in collection["variable"]
    }


def test_postman_examples_match_required_fields_and_domain_rules() -> None:
    """Keep examples valid beyond the fields OpenAPI can mark as required."""
    spec = create_app().openapi()
    collection = _read_json(POSTMAN_PATH)
    requests = {
        item["name"]: item
        for folder in collection["item"]
        for item in folder["item"]
    }
    components = spec["components"]["schemas"]

    for path, path_item in spec["paths"].items():
        for method, operation in path_item.items():
            if method not in HTTP_METHODS:
                continue
            body_schema = (
                operation.get("requestBody", {})
                .get("content", {})
                .get("application/json", {})
                .get("schema")
            )
            if not body_schema:
                continue
            if "$ref" in body_schema:
                model_name = body_schema["$ref"].rsplit("/", 1)[-1]
                body_schema = components[model_name]
            request_name = f"{method.upper()} {path}"
            body = json.loads(requests[request_name]["request"]["body"]["raw"])
            assert set(body_schema.get("required", [])) <= body.keys()

    permission = json.loads(
        requests["POST /v1/permissions"]["request"]["body"]["raw"],
    )
    assert permission["name"] == "users:read"

    source = json.loads(
        requests["POST /v1/knowledge/sources"]["request"]["body"]["raw"],
    )
    assert source["source_type"] == "manual"
    assert source["content"].strip()
    assert source["content_type"] == "text/markdown"

    user_roles = json.loads(
        requests["PUT /v1/users/{username}/roles"]["request"]["body"]["raw"],
    )
    role_permissions = json.loads(
        requests["PUT /v1/roles/{role_id}/permissions"]["request"]["body"][
            "raw"
        ],
    )
    assert user_roles["role_ids"]
    assert role_permissions["permission_ids"]

    ticket_query = requests["GET /v1/tickets"]["request"]["url"]
    query = {item["key"]: item for item in ticket_query["query"]}
    assert query["status"]["value"] == "{{status}}"
    assert query["status"]["disabled"] is True
    assert query["priority"]["value"] == "{{priority}}"
    assert query["priority"]["disabled"] is True
    assert "status=" not in ticket_query["raw"]
    assert "priority=" not in ticket_query["raw"]

    variables = {item["key"]: item["value"] for item in collection["variable"]}
    assert variables["username"] == "ada-lovelace"
    assert variables["thread_slug"] == "hello-world"
    login_script = requests["POST /v1/login"]["event"][0]["script"]["exec"]
    assert any("body.user.username" in line for line in login_script)
