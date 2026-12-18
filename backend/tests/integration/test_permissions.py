"""Integration tests for permissions and RBAC assignments."""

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
    name: str,
) -> dict[str, Any]:
    """Create a role through the API and return its body."""
    response = await client.post(
        "/v1/roles",
        headers=headers,
        json={"name": name},
    )
    assert response.status_code == 201
    body: dict[str, Any] = response.json()
    return body


async def create_permission(
    client: httpx.AsyncClient,
    headers: dict[str, str],
    name: str,
) -> dict[str, Any]:
    """Create a permission through the API, reusing seeded ones."""
    response = await client.post(
        "/v1/permissions",
        headers=headers,
        json={"name": name},
    )
    if response.status_code == 422:
        listing = await client.get("/v1/permissions", headers=headers)
        assert listing.status_code == 200
        return next(
            item for item in listing.json()["data"] if item["name"] == name
        )
    assert response.status_code == 201
    body: dict[str, Any] = response.json()
    return body


async def test_permissions_require_authentication(
    client: httpx.AsyncClient,
) -> None:
    """Reject unauthenticated permission requests."""
    listing = await client.get("/v1/permissions")
    creating = await client.post(
        "/v1/permissions",
        json={"name": "users:read"},
    )
    grants = await client.get("/v1/roles/1/permissions")
    effective = await client.get("/v1/users/1/permissions")

    assert listing.status_code == 401
    assert creating.status_code == 401
    assert grants.status_code == 401
    assert effective.status_code == 401


async def test_permission_crud(client: httpx.AsyncClient) -> None:
    """Create, list, show, update and delete a permission."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])
    other = await register_user(
        client,
        name="Grace",
        email="grace@example.com",
    )
    other_headers = auth_header(other["token"])
    admin = await admin_headers(client)

    created = await create_permission(client, admin, "users:create")
    permission_id = created["id"]

    assert created["name"] == "users:create"
    assert created["resource"] == "users"
    assert created["action"] == "create"

    listed = await client.get("/v1/permissions", headers=other_headers)
    shown = await client.get(
        f"/v1/permissions/{permission_id}",
        headers=other_headers,
    )
    forbidden = await client.put(
        f"/v1/permissions/{permission_id}",
        headers=other_headers,
        json={"name": "channels:update"},
    )
    updated = await client.put(
        f"/v1/permissions/{permission_id}",
        headers=admin,
        json={"description": "Edited by an administrator."},
    )
    deleted = await client.delete(
        f"/v1/permissions/{permission_id}",
        headers=admin,
    )
    missing = await client.get(
        f"/v1/permissions/{permission_id}",
        headers=headers,
    )

    assert listed.status_code == 200
    assert permission_id in [item["id"] for item in listed.json()["data"]]
    assert shown.status_code == 200
    assert forbidden.status_code == 403
    assert updated.status_code == 200
    assert updated.json()["description"] == "Edited by an administrator."
    assert updated.json()["resource"] == "users"
    assert updated.json()["action"] == "create"
    assert deleted.status_code == 204
    assert missing.status_code == 404
    assert missing.json()["code"] == "permission_not_found"


async def test_permission_name_validation_and_uniqueness(
    client: httpx.AsyncClient,
) -> None:
    """Require ``<resource>:<action>`` names and reject duplicates."""
    await register_user(client)
    admin = await admin_headers(client)
    await create_permission(client, admin, "users:read")

    malformed = await client.post(
        "/v1/permissions",
        headers=admin,
        json={"name": "usersread"},
    )
    unknown_resource = await client.post(
        "/v1/permissions",
        headers=admin,
        json={"name": "widgets:read"},
    )
    duplicate = await client.post(
        "/v1/permissions",
        headers=admin,
        json={"name": "users:read"},
    )

    assert malformed.status_code == 422
    assert malformed.json()["code"] == "invalid_permission_name"
    assert unknown_resource.status_code == 422
    assert unknown_resource.json()["code"] == "invalid_permission_name"
    assert duplicate.status_code == 422
    assert duplicate.json()["code"] == "permission_name_already_taken"


async def test_permission_create_rejects_derived_fields(
    client: httpx.AsyncClient,
) -> None:
    """Reject resource and action in permission payloads."""
    admin = await admin_headers(client)

    response = await client.post(
        "/v1/permissions",
        headers=admin,
        json={"name": "users:read", "resource": "users"},
    )

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert "resource" in response.json()["errors"]


async def test_role_permission_assignment(
    client: httpx.AsyncClient,
) -> None:
    """Grant, list, replace and detach a role's permissions."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])
    admin = await admin_headers(client)
    editor = await create_role(client, admin, "Editor")
    viewer = await create_role(client, admin, "Viewer")
    users_read = await create_permission(client, admin, "users:read")
    threads_create = await create_permission(client, admin, "threads:create")

    initially_empty = await client.get(
        f"/v1/roles/{editor['id']}/permissions",
        headers=headers,
    )
    granted = await client.put(
        f"/v1/roles/{editor['id']}/permissions",
        headers=admin,
        json={"permission_ids": [users_read["id"], threads_create["id"]]},
    )
    listed = await client.get(
        f"/v1/roles/{editor['id']}/permissions",
        headers=headers,
    )
    replaced = await client.put(
        f"/v1/roles/{editor['id']}/permissions",
        headers=admin,
        json={"permission_ids": [threads_create["id"]]},
    )
    detached = await client.delete(
        f"/v1/roles/{editor['id']}/permissions/{threads_create['id']}",
        headers=admin,
    )
    after_detach = await client.get(
        f"/v1/roles/{editor['id']}/permissions",
        headers=headers,
    )
    cleared = await client.put(
        f"/v1/roles/{editor['id']}/permissions",
        headers=admin,
        json={"permission_ids": []},
    )

    assert initially_empty.status_code == 200
    assert initially_empty.json()["data"] == []
    assert granted.status_code == 200
    assert {item["id"] for item in granted.json()["data"]} == {
        users_read["id"],
        threads_create["id"],
    }
    assert {item["id"] for item in listed.json()["data"]} == {
        users_read["id"],
        threads_create["id"],
    }
    assert [item["id"] for item in replaced.json()["data"]] == [
        threads_create["id"],
    ]
    assert detached.status_code == 204
    assert after_detach.json()["data"] == []
    assert cleared.json()["data"] == []
    assert viewer["slug"] == "viewer"


async def test_role_permission_assignment_validates_records(
    client: httpx.AsyncClient,
) -> None:
    """Reject grants for missing roles and permissions."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])
    admin = await admin_headers(client)
    editor = await create_role(client, admin, "Editor")
    users_read = await create_permission(client, admin, "users:read")

    missing_role = await client.get(
        "/v1/roles/999/permissions",
        headers=headers,
    )
    missing_permission_sync = await client.put(
        f"/v1/roles/{editor['id']}/permissions",
        headers=admin,
        json={"permission_ids": [999]},
    )
    missing_permission_detach = await client.delete(
        f"/v1/roles/{editor['id']}/permissions/999",
        headers=admin,
    )
    listed = await client.get(
        f"/v1/roles/{editor['id']}/permissions",
        headers=headers,
    )

    assert missing_role.status_code == 404
    assert missing_role.json()["code"] == "role_not_found"
    assert missing_permission_sync.status_code == 404
    assert missing_permission_sync.json()["code"] == "permission_not_found"
    assert missing_permission_detach.status_code == 404
    assert listed.json()["data"] == []
    assert users_read["resource"] == "users"


async def test_user_effective_permissions_flow_through_roles(
    client: httpx.AsyncClient,
) -> None:
    """List a user's permissions once across all assigned roles."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])
    username = registered["user"]["username"]
    admin = await admin_headers(client)
    editor = await create_role(client, admin, "Editor")
    viewer = await create_role(client, admin, "Viewer")
    users_read = await create_permission(client, admin, "users:read")
    threads_create = await create_permission(client, admin, "threads:create")
    replies_delete = await create_permission(client, admin, "replies:delete")
    await client.put(
        f"/v1/roles/{editor['id']}/permissions",
        headers=admin,
        json={"permission_ids": [users_read["id"], threads_create["id"]]},
    )
    await client.put(
        f"/v1/roles/{viewer['id']}/permissions",
        headers=admin,
        json={"permission_ids": [threads_create["id"], replies_delete["id"]]},
    )
    await client.put(
        f"/v1/users/{username}/roles",
        headers=admin,
        json={"role_ids": [editor["id"], viewer["id"]]},
    )

    effective = await client.get(
        f"/v1/users/{username}/permissions",
        headers=headers,
    )

    assert effective.status_code == 200
    assert [item["name"] for item in effective.json()["data"]] == [
        "replies:delete",
        "threads:create",
        "users:read",
    ]


async def test_user_effective_permissions_are_owner_only(
    client: httpx.AsyncClient,
) -> None:
    """Only the account owner may list their effective permissions."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])
    username = registered["user"]["username"]
    other = await register_user(
        client,
        name="Grace",
        email="grace@example.com",
    )
    other_headers = auth_header(other["token"])

    viewing = await client.get(
        f"/v1/users/{username}/permissions",
        headers=other_headers,
    )
    missing = await client.get(
        "/v1/users/999/permissions",
        headers=headers,
    )

    assert viewing.status_code == 403
    assert viewing.json()["code"] == "forbidden"
    assert missing.status_code == 404
    assert missing.json()["code"] == "user_not_found"
