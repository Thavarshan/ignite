"""Tests for the checked-in API reference artifacts."""

import json
from pathlib import Path
from typing import Any, cast

from ignite.bootstrap.app import create_app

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
