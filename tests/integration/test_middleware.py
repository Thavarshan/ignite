"""Integration tests for the default middleware stack."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import httpx


async def test_cors_headers_are_added_for_allowed_origins(
    client: httpx.AsyncClient,
) -> None:
    """Expose CORS headers for origins in the configured allow list."""
    response = await client.get(
        "/up",
        headers={"Origin": "http://localhost:3000"},
    )

    assert response.status_code == 200
    assert (
        response.headers["access-control-allow-origin"]
        == "http://localhost:3000"
    )


async def test_cors_rejects_unlisted_origins(client: httpx.AsyncClient) -> None:
    """Withhold the allow-origin header from origins not configured."""
    response = await client.get(
        "/up",
        headers={"Origin": "https://example.com"},
    )

    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers


async def test_profiling_header_is_off_by_default(
    client: httpx.AsyncClient,
) -> None:
    """Omit request timing unless profiling is explicitly enabled."""
    response = await client.get("/up")

    assert "server-timing" not in response.headers


async def test_browser_requests_are_rejected(client: httpx.AsyncClient) -> None:
    """Reject requests that ask for an HTML page."""
    response = await client.get(
        "/up",
        headers={"Accept": "text/html"},
    )

    assert response.status_code == 406


async def test_unknown_routes_are_not_authentication_errors(
    client: httpx.AsyncClient,
) -> None:
    """Let the router return 404 for paths outside the API."""
    response = await client.get("/missing")

    assert response.status_code == 404


async def test_protected_api_requires_authentication(
    client: httpx.AsyncClient,
) -> None:
    """Protect paths under the configured auth prefix."""
    response = await client.get("/v1/users")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
