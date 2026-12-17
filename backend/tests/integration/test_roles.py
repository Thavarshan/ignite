"""Integration tests for the role resources."""

from typing import Any

import httpx

from tests.integration.helpers import (
    admin_headers,
    auth_header,
    register_user,
)


async def create_role(
    client: httpx.AsyncClient,
    headers: dict[str, str],
    **overrides: str,
) -> dict[str, Any]:
    """Create a role through the API and return its body."""
    payload = {
        "name": "Editor",
        "description": "Can edit content",
        **overrides,
    }
    response = await client.post("/v1/roles", headers=headers, json=payload)
    assert response.status_code == 201
    body: dict[str, Any] = response.json()
    return body


async def test_roles_require_authentication(
    client: httpx.AsyncClient,
) -> None:
    """Reject unauthenticated role requests."""
    listing = await client.get("/v1/roles")
    creating = await client.post("/v1/roles", json={"name": "Editor"})
    assignments = await client.get("/v1/users/1/roles")

    assert listing.status_code == 401
    assert creating.status_code == 401
    assert assignments.status_code == 401


async def test_role_crud(client: httpx.AsyncClient) -> None:
    """Create, list, show, update and delete a role."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])
    other = await register_user(
        client,
        name="Grace",
        email="grace@example.com",
    )
    other_headers = auth_header(other["token"])
    admin = await admin_headers(client)

    created = await create_role(client, admin)
    role_id = created["id"]

    assert created["slug"] == "editor"
    assert created["description"] == "Can edit content"

    listed = await client.get("/v1/roles", headers=other_headers)
    shown = await client.get(
        f"/v1/roles/{role_id}",
        headers=other_headers,
    )
    forbidden = await client.put(
        f"/v1/roles/{role_id}",
        headers=other_headers,
        json={"name": "Publisher"},
    )
    updated = await client.put(
        f"/v1/roles/{role_id}",
        headers=admin,
        json={"name": "Publisher"},
    )
    deleted = await client.delete(
        f"/v1/roles/{role_id}",
        headers=admin,
    )
    missing = await client.get(
        f"/v1/roles/{role_id}",
        headers=headers,
    )

    assert listed.status_code == 200
    assert role_id in [item["id"] for item in listed.json()["data"]]
    assert shown.status_code == 200
    assert forbidden.status_code == 403
    assert updated.status_code == 200
    assert updated.json()["name"] == "Publisher"
    assert updated.json()["slug"] == "publisher"
    assert deleted.status_code == 204
    assert missing.status_code == 404
    assert missing.json()["code"] == "role_not_found"


async def test_role_create_rejects_a_supplied_slug(
    client: httpx.AsyncClient,
) -> None:
    """Reject slugs in role payloads; the service generates them."""
    admin = await admin_headers(client)

    response = await client.post(
        "/v1/roles",
        headers=admin,
        json={"name": "Editor", "slug": "editor"},
    )

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert "slug" in response.json()["errors"]


async def test_user_role_assignment(client: httpx.AsyncClient) -> None:
    """Assign, list, replace and detach a user's roles."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])
    username = registered["user"]["username"]
    admin = await admin_headers(client)
    editor = await create_role(client, admin, name="Editor")
    viewer = await create_role(client, admin, name="Viewer")

    initially_empty = await client.get(
        f"/v1/users/{username}/roles",
        headers=headers,
    )
    assigned = await client.put(
        f"/v1/users/{username}/roles",
        headers=admin,
        json={"role_ids": [editor["id"], viewer["id"], editor["id"]]},
    )
    listed = await client.get(
        f"/v1/users/{username}/roles",
        headers=admin,
    )
    replaced = await client.put(
        f"/v1/users/{username}/roles",
        headers=admin,
        json={"role_ids": [viewer["id"]]},
    )
    detached = await client.delete(
        f"/v1/users/{username}/roles/{viewer['id']}",
        headers=admin,
    )
    after_detach = await client.get(
        f"/v1/users/{username}/roles",
        headers=admin,
    )
    detached_again = await client.delete(
        f"/v1/users/{username}/roles/{viewer['id']}",
        headers=admin,
    )
    cleared = await client.put(
        f"/v1/users/{username}/roles",
        headers=admin,
        json={"role_ids": []},
    )

    assert initially_empty.status_code == 200
    assert [item["slug"] for item in initially_empty.json()["data"]] == [
        "user",
    ]
    assert assigned.status_code == 200
    assert {item["id"] for item in assigned.json()["data"]} == {
        editor["id"],
        viewer["id"],
    }
    assert {item["id"] for item in listed.json()["data"]} == {
        editor["id"],
        viewer["id"],
    }
    assert [item["id"] for item in replaced.json()["data"]] == [
        viewer["id"],
    ]
    assert detached.status_code == 204
    assert after_detach.json()["data"] == []
    assert detached_again.status_code == 204
    assert cleared.json()["data"] == []


async def test_user_role_assignment_is_restricted_to_the_owner(
    client: httpx.AsyncClient,
) -> None:
    """Only the account owner may view or change their roles."""
    registered = await register_user(client)
    username = registered["user"]["username"]
    other = await register_user(
        client,
        name="Grace",
        email="grace@example.com",
    )
    other_headers = auth_header(other["token"])
    admin = await admin_headers(client)
    editor = await create_role(client, admin, name="Editor")

    viewing = await client.get(
        f"/v1/users/{username}/roles",
        headers=other_headers,
    )
    syncing = await client.put(
        f"/v1/users/{username}/roles",
        headers=other_headers,
        json={"role_ids": [editor["id"]]},
    )
    detaching = await client.delete(
        f"/v1/users/{username}/roles/{editor['id']}",
        headers=other_headers,
    )

    assert viewing.status_code == 403
    assert viewing.json()["code"] == "forbidden"
    assert syncing.status_code == 403
    assert detaching.status_code == 403


async def test_user_role_assignment_validates_records(
    client: httpx.AsyncClient,
) -> None:
    """Reject assignments for missing users and roles."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])
    username = registered["user"]["username"]
    admin = await admin_headers(client)
    editor = await create_role(client, admin, name="Editor")

    missing_user = await client.get(
        "/v1/users/999/roles",
        headers=headers,
    )
    missing_role_sync = await client.put(
        f"/v1/users/{username}/roles",
        headers=admin,
        json={"role_ids": [999]},
    )
    missing_role_detach = await client.delete(
        f"/v1/users/{username}/roles/999",
        headers=admin,
    )
    listed = await client.get(
        f"/v1/users/{username}/roles",
        headers=headers,
    )

    assert missing_user.status_code == 404
    assert missing_user.json()["code"] == "user_not_found"
    assert missing_role_sync.status_code == 404
    assert missing_role_sync.json()["code"] == "role_not_found"
    assert missing_role_detach.status_code == 404
    assert missing_role_detach.json()["code"] == "role_not_found"
    assert [item["slug"] for item in listed.json()["data"]] == ["user"]
    assert editor["slug"] == "editor"


async def test_users_cannot_grant_themselves_roles(
    client: httpx.AsyncClient,
) -> None:
    """Refuse role grants on one's own record without roles:update."""
    registered = await register_user(client)
    username = registered["user"]["username"]
    headers = auth_header(registered["token"])
    admin = await admin_headers(client)
    editor = await create_role(client, admin, name="Editor")

    response = await client.put(
        f"/v1/users/{username}/roles",
        headers=headers,
        json={"role_ids": [editor["id"]]},
    )
    listed = await client.get(f"/v1/users/{username}/roles", headers=headers)

    assert response.status_code == 403
    assert listed.status_code == 200
    assert [role["slug"] for role in listed.json()["data"]] == ["user"]
