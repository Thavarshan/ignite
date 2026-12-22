"""Integration tests for the user resource."""

import httpx

from tests.integration.helpers import (
    admin_headers,
    auth_header,
    register_user,
)


async def test_index_requires_authentication(
    client: httpx.AsyncClient,
) -> None:
    """Reject unauthenticated listing requests."""
    response = await client.get("/v1/users")

    assert response.status_code == 401


async def test_index_lists_only_own_record_for_members(
    client: httpx.AsyncClient,
) -> None:
    """Members see only their own record, never other accounts."""
    body = await register_user(client)
    await register_user(client, name="Grace", email="grace@example.com")
    headers = auth_header(body["token"])

    response = await client.get("/v1/users", headers=headers)

    assert response.status_code == 200
    data = response.json()["data"]
    assert len(data) == 1
    assert data[0]["id"] == body["user"]["id"]


async def test_index_lists_every_user_for_administrators(
    client: httpx.AsyncClient,
) -> None:
    """Administrators list every account, one page at a time."""
    await register_user(client)
    await register_user(client, name="Grace", email="grace@example.com")
    headers = await admin_headers(client)

    everyone = await client.get("/v1/users", headers=headers)
    first_page = await client.get(
        "/v1/users?limit=2&offset=0",
        headers=headers,
    )
    second_page = await client.get(
        "/v1/users?limit=2&offset=2",
        headers=headers,
    )

    assert everyone.status_code == 200
    emails = {user["email"] for user in everyone.json()["data"]}
    assert {"ada@example.com", "grace@example.com"} <= emails
    assert len(first_page.json()["data"]) == 2
    assert len(second_page.json()["data"]) >= 1


async def test_show_returns_user(client: httpx.AsyncClient) -> None:
    """Show a single user."""
    body = await register_user(client)
    headers = auth_header(body["token"])
    username = body["user"]["username"]

    response = await client.get(f"/v1/users/{username}", headers=headers)

    assert response.status_code == 200
    assert response.json()["email"] == "ada@example.com"


async def test_show_another_user_returns_public_profile(
    client: httpx.AsyncClient,
) -> None:
    """Show another user's profile without their email address."""
    registered = await register_user(client)
    other = await register_user(
        client,
        name="Grace",
        email="grace@example.com",
    )
    username = other["user"]["username"]

    response = await client.get(
        f"/v1/users/{username}",
        headers=auth_header(registered["token"]),
    )

    assert response.status_code == 200
    assert response.json() == {
        "name": "Grace",
        "username": username,
        "created_at": other["user"]["created_at"],
    }


async def test_activity_is_owner_and_admin_only(
    client: httpx.AsyncClient,
) -> None:
    """Keep account activity private from unrelated signed-in users."""
    owner = await register_user(client)
    other = await register_user(
        client,
        name="Grace",
        email="grace@example.com",
    )
    username = owner["user"]["username"]

    owner_response = await client.get(
        f"/v1/users/{username}/activity",
        headers=auth_header(owner["token"]),
    )
    forbidden_response = await client.get(
        f"/v1/users/{username}/activity",
        headers=auth_header(other["token"]),
    )
    admin_response = await client.get(
        f"/v1/users/{username}/activity",
        headers=await admin_headers(client),
    )

    assert owner_response.status_code == 200
    activities = owner_response.json()["data"]
    assert {entry["action"] for entry in activities} >= {
        "account.registered",
        "access.role_assigned",
    }
    assert all("email" not in entry for entry in activities)
    assert all("event_id" not in entry for entry in activities)
    assert all("actor_user_id" not in entry for entry in activities)
    assert "ada@example.com" not in owner_response.text
    assert "password" not in owner_response.text
    assert forbidden_response.status_code == 403
    assert admin_response.status_code == 200
    assert admin_response.json()["total"] >= 2


async def test_activity_requires_authentication(
    client: httpx.AsyncClient,
) -> None:
    """Require authentication before accessing an activity timeline."""
    response = await client.get("/v1/users/ada/activity")

    assert response.status_code == 401


async def test_show_missing_user(client: httpx.AsyncClient) -> None:
    """Return 404 for an unknown user."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])

    response = await client.get("/v1/users/999", headers=headers)

    assert response.status_code == 404
    assert response.json()["code"] == "user_not_found"


async def test_update_changes_user(client: httpx.AsyncClient) -> None:
    """Update an existing user."""
    body = await register_user(client)
    headers = auth_header(body["token"])
    username = body["user"]["username"]

    response = await client.put(
        f"/v1/users/{username}",
        headers=headers,
        json={"name": "Ada Lovelace"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Ada Lovelace"


async def test_update_rejects_duplicate_email(
    client: httpx.AsyncClient,
) -> None:
    """Refuse an update onto another user's email."""
    first = await register_user(client)
    headers = auth_header(first["token"])
    second = await register_user(
        client,
        name="Grace",
        email="grace@example.com",
    )

    response = await client.put(
        f"/v1/users/{first['user']['username']}",
        headers=headers,
        json={"email": second["user"]["email"]},
    )

    assert response.status_code == 422


async def test_update_missing_user(client: httpx.AsyncClient) -> None:
    """Return 404 when updating an unknown user."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])

    response = await client.put(
        "/v1/users/999",
        headers=headers,
        json={"name": "Nobody"},
    )

    assert response.status_code == 404


async def test_delete_removes_user(client: httpx.AsyncClient) -> None:
    """Delete the current user; its token stops working afterwards."""
    body = await register_user(client)
    headers = auth_header(body["token"])
    username = body["user"]["username"]

    deleted = await client.delete(
        f"/v1/users/{username}",
        headers=headers,
    )
    missing = await client.get(
        f"/v1/users/{username}",
        headers=headers,
    )

    assert deleted.status_code == 204
    assert missing.status_code == 401


async def test_delete_missing_user(client: httpx.AsyncClient) -> None:
    """Return 404 when deleting an unknown user."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])

    response = await client.delete("/v1/users/999", headers=headers)

    assert response.status_code == 404


async def test_usernames_are_generated_unique_and_addressable(
    client: httpx.AsyncClient,
) -> None:
    """Generate hyphenated, unique usernames and address users only by them."""
    first = await register_user(
        client, name="Ada Lovelace", email="ada@example.com"
    )
    second = await register_user(
        client, name="Ada Lovelace", email="ada2@example.com"
    )
    headers = auth_header(first["token"])

    assert first["user"]["username"] == "ada-lovelace"
    assert second["user"]["username"] == "ada-lovelace-2"

    shown = await client.get("/v1/users/ada-lovelace", headers=headers)
    by_id = await client.get(
        f"/v1/users/{first['user']['id']}", headers=headers
    )
    renamed = await client.put(
        "/v1/users/ada-lovelace",
        headers=headers,
        json={"username": "someone-else"},
    )

    assert shown.status_code == 200
    assert shown.json()["id"] == first["user"]["id"]
    assert by_id.status_code == 404
    assert renamed.status_code == 422


async def test_store_creates_user_for_administrators(
    client: httpx.AsyncClient,
) -> None:
    """Let an administrator add an account that cannot sign in yet."""
    headers = await admin_headers(client)

    response = await client.post(
        "/v1/users",
        headers=headers,
        json={"name": "Grace Hopper", "email": "grace@example.com"},
    )

    assert response.status_code == 201
    created = response.json()
    assert created["email"] == "grace@example.com"
    assert created["username"] == "grace-hopper"
    assert "token" not in created
    assert created["invitation_pending"] is True
    login = await client.post(
        "/v1/login",
        json={"email": "grace@example.com", "password": "password123"},
    )
    assert login.status_code == 422


async def test_resend_invitation_for_a_pending_user(
    client: httpx.AsyncClient,
) -> None:
    """Let an administrator send a pending user a fresh invitation."""
    headers = await admin_headers(client)
    await client.post(
        "/v1/users",
        headers=headers,
        json={"name": "Grace Hopper", "email": "grace@example.com"},
    )

    response = await client.post(
        "/v1/users/grace-hopper/invitation",
        headers=headers,
    )

    assert response.status_code == 204


async def test_resend_invitation_is_refused_after_the_password_is_set(
    client: httpx.AsyncClient,
) -> None:
    """Refuse to resend to a user who already chose a password."""
    headers = await admin_headers(client)
    body = await register_user(client)

    response = await client.post(
        f"/v1/users/{body['user']['username']}/invitation",
        headers=headers,
    )

    assert response.status_code == 422
    assert response.json()["code"] == "invitation_not_pending"


async def test_resend_invitation_requires_the_users_create_permission(
    client: httpx.AsyncClient,
) -> None:
    """Forbid members from resending invitations, known user or not."""
    body = await register_user(client)
    await client.post(
        "/v1/users",
        headers=await admin_headers(client),
        json={"name": "Grace Hopper", "email": "grace@example.com"},
    )

    response = await client.post(
        "/v1/users/grace-hopper/invitation",
        headers=auth_header(body["token"]),
    )
    missing = await client.post(
        "/v1/users/nobody-here/invitation",
        headers=auth_header(body["token"]),
    )

    assert response.status_code == 403
    assert missing.status_code == 403


async def test_password_setup_rejects_unknown_links(
    client: httpx.AsyncClient,
) -> None:
    """Refuse a setup link that was never issued."""
    response = await client.post(
        "/v1/password/setup",
        json={"token": "never-issued", "password": "password123"},
    )

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_setup_token"


async def test_password_setup_validates_the_password(
    client: httpx.AsyncClient,
) -> None:
    """Reject a short password before looking at the link."""
    response = await client.post(
        "/v1/password/setup",
        json={"token": "never-issued", "password": "short"},
    )

    assert response.status_code == 422


async def test_store_assigns_the_requested_elevated_role(
    client: httpx.AsyncClient,
) -> None:
    """Give an administrator-added account the role it was asked for."""
    headers = await admin_headers(client)

    created = await client.post(
        "/v1/users",
        headers=headers,
        json={
            "name": "Grace Hopper",
            "email": "grace@example.com",
            "role": "agent",
        },
    )
    assert created.status_code == 201

    roles = await client.get(
        "/v1/users/grace-hopper/roles",
        headers=headers,
    )
    assert roles.status_code == 200
    assert "agent" in [role["slug"] for role in roles.json()["data"]]


async def test_store_rejects_members(client: httpx.AsyncClient) -> None:
    """Forbid account creation for members without users:create."""
    body = await register_user(client)

    response = await client.post(
        "/v1/users",
        headers=auth_header(body["token"]),
        json={
            "name": "Grace Hopper",
            "email": "grace@example.com",
        },
    )

    assert response.status_code == 403
    assert response.json()["code"] == "forbidden"


async def test_store_requires_authentication(client: httpx.AsyncClient) -> None:
    """Reject account creation without a bearer token."""
    response = await client.post(
        "/v1/users",
        json={
            "name": "Grace Hopper",
            "email": "grace@example.com",
        },
    )

    assert response.status_code == 401


async def test_store_validates_the_payload(client: httpx.AsyncClient) -> None:
    """Reject a missing name."""
    headers = await admin_headers(client)

    response = await client.post(
        "/v1/users",
        headers=headers,
        json={"email": "grace@example.com"},
    )

    assert response.status_code == 422
