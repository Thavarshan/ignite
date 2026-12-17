"""Shared helpers for integration tests."""

from typing import Any

import httpx


def auth_header(token: str) -> dict[str, str]:
    """Build a bearer authorization header."""
    return {"Authorization": f"Bearer {token}"}


async def admin_headers(
    client: httpx.AsyncClient,
) -> dict[str, str]:
    """Log in as the seeded administrator and return its headers."""
    response = await client.post(
        "/v1/login",
        json={
            "email": "admin@example.com",
            "password": "password123",
        },
    )
    assert response.status_code == 200
    return auth_header(response.json()["token"])


async def register_user(
    client: httpx.AsyncClient,
    **overrides: str,
) -> dict[str, Any]:
    """Register a user, assign the default user role, return its body."""
    payload = {
        "name": "Ada",
        "email": "ada@example.com",
        "password": "password123",
        **overrides,
    }
    response = await client.post("/v1/register", json=payload)
    assert response.status_code == 201
    body: dict[str, Any] = response.json()
    await _assign_default_role(client, body["user"]["username"])
    return body


async def _assign_default_role(
    client: httpx.AsyncClient,
    username: str,
) -> None:
    """Assign the default ``user`` role to a freshly registered user."""
    headers = await admin_headers(client)
    roles = await client.get("/v1/roles", headers=headers)
    assert roles.status_code == 200
    role_id = next(
        item["id"] for item in roles.json()["data"] if item["slug"] == "user"
    )
    assigned = await client.put(
        f"/v1/users/{username}/roles",
        headers=headers,
        json={"role_ids": [role_id]},
    )
    assert assigned.status_code == 200
