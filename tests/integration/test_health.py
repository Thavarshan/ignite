"""Integration tests for health and API documentation."""

import httpx


async def test_health_check(client: httpx.AsyncClient) -> None:
    """Serve both health endpoints."""
    responses = [await client.get("/health"), await client.get("/up")]

    assert all(response.status_code == 200 for response in responses)
    assert all(response.json() == {"status": "ok"} for response in responses)


async def test_openapi_document_lists_routes(
    client: httpx.AsyncClient,
) -> None:
    """Expose the canonical API routes in the OpenAPI document."""
    response = await client.get("/openapi.json")

    assert response.status_code == 200
    spec = response.json()
    paths = spec["paths"]
    assert spec["info"]["version"] == "0.3.0"
    assert "BearerAuth" in spec["components"]["securitySchemes"]
    assert "ApiError" in spec["components"]["schemas"]
    assert "/v1/register" in paths
    assert "/v1/models" in paths
    assert "/v1/users/{username}" in paths


async def test_unknown_route_returns_json_error(
    client: httpx.AsyncClient,
) -> None:
    """Render framework errors through the central error handler."""
    response = await client.get("/missing")

    assert response.status_code == 404
    assert response.json() == {
        "code": "not_found",
        "message": "Not Found",
    }
