"""Integration tests for the forum resources."""

from typing import Any

import httpx

from tests.integration.helpers import (
    admin_headers,
    auth_header,
    register_user,
)


async def create_channel(
    client: httpx.AsyncClient,
    headers: dict[str, str],
    **overrides: str,
) -> dict[str, Any]:
    """Create a channel as the admin and return its body.

    Channel creation is admin-only, so the helper authenticates
    as the seeded administrator regardless of ``headers``.
    """
    headers = await admin_headers(client)
    payload = {
        "name": "General",
        "description": "General discussion",
        **overrides,
    }
    response = await client.post("/v1/channels", headers=headers, json=payload)
    assert response.status_code == 201
    body: dict[str, Any] = response.json()
    return body


async def create_thread(
    client: httpx.AsyncClient,
    headers: dict[str, str],
    channel_slug: str,
    **overrides: str,
) -> dict[str, Any]:
    """Create a thread through the API and return its body."""
    payload = {"title": "Hello world", "body": "Opening post", **overrides}
    response = await client.post(
        f"/v1/channels/{channel_slug}/threads",
        headers=headers,
        json=payload,
    )
    assert response.status_code == 201
    body: dict[str, Any] = response.json()
    return body


async def create_reply(
    client: httpx.AsyncClient,
    headers: dict[str, str],
    thread_slug: str,
    **overrides: str,
) -> dict[str, Any]:
    """Create a reply through the API and return its body."""
    payload = {"body": "First reply", **overrides}
    response = await client.post(
        f"/v1/threads/{thread_slug}/replies",
        headers=headers,
        json=payload,
    )
    assert response.status_code == 201
    body: dict[str, Any] = response.json()
    return body


async def test_channels_require_authentication(
    client: httpx.AsyncClient,
) -> None:
    """Reject unauthenticated channel requests."""
    listing = await client.get("/v1/channels")
    creating = await client.post(
        "/v1/channels",
        json={"name": "General"},
    )
    threads = await client.get("/v1/channels/general/threads")
    replies = await client.get("/v1/threads/hello-world/replies")

    assert listing.status_code == 401
    assert creating.status_code == 401
    assert threads.status_code == 401
    assert replies.status_code == 401


async def test_channel_crud(client: httpx.AsyncClient) -> None:
    """Create, list, show, update and delete a channel by its slug."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])
    admin = await admin_headers(client)

    created = await create_channel(client, headers)
    slug = created["slug"]

    assert slug == "general"

    listed = await client.get("/v1/channels", headers=headers)
    shown = await client.get(f"/v1/channels/{slug}", headers=headers)
    forbidden_update = await client.put(
        f"/v1/channels/{slug}",
        headers=headers,
        json={"name": "Announcements"},
    )
    forbidden_delete = await client.delete(
        f"/v1/channels/{slug}",
        headers=headers,
    )
    updated = await client.put(
        f"/v1/channels/{slug}",
        headers=admin,
        json={"name": "Announcements"},
    )
    deleted = await client.delete(
        "/v1/channels/announcements",
        headers=admin,
    )
    missing = await client.get(
        "/v1/channels/announcements",
        headers=headers,
    )

    assert listed.status_code == 200
    assert [item["slug"] for item in listed.json()["data"]] == [slug]
    assert shown.status_code == 200
    assert shown.json()["id"] == created["id"]
    assert forbidden_update.status_code == 403
    assert forbidden_delete.status_code == 403
    assert updated.status_code == 200
    assert updated.json()["name"] == "Announcements"
    assert updated.json()["slug"] == "announcements"
    assert deleted.status_code == 204
    assert missing.status_code == 404
    assert missing.json()["code"] == "channel_not_found"


async def test_channel_slugs_are_generated_and_unique(
    client: httpx.AsyncClient,
) -> None:
    """Generate unique slugs from channel names."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])
    first = await create_channel(client, headers)
    second = await create_channel(client, headers)
    other = await create_channel(client, headers, name="Random")
    renamed = await client.put(
        f"/v1/channels/{other['slug']}",
        headers=await admin_headers(client),
        json={"name": "General"},
    )

    assert first["slug"] == "general"
    assert second["slug"] == "general-2"
    assert renamed.status_code == 200
    assert renamed.json()["slug"] == "general-3"


async def test_channel_update_and_delete_require_ownership(
    client: httpx.AsyncClient,
) -> None:
    """Forbid non-administrators from modifying a channel."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])
    channel = await create_channel(client, headers)
    second = await register_user(
        client,
        name="Grace",
        email="grace@example.com",
    )
    other_headers = auth_header(second["token"])

    updated = await client.put(
        f"/v1/channels/{channel['slug']}",
        headers=other_headers,
        json={"name": "Hijacked"},
    )
    deleted = await client.delete(
        f"/v1/channels/{channel['slug']}",
        headers=other_headers,
    )
    shown = await client.get(
        f"/v1/channels/{channel['slug']}",
        headers=other_headers,
    )

    assert updated.status_code == 403
    assert deleted.status_code == 403
    assert shown.status_code == 200


async def test_channel_validation_and_missing_channel(
    client: httpx.AsyncClient,
) -> None:
    """Reject invalid payloads and unknown channel slugs."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])

    invalid = await client.post(
        "/v1/channels",
        headers=headers,
        json={"name": ""},
    )
    with_slug = await client.post(
        "/v1/channels",
        headers=headers,
        json={"name": "General", "slug": "custom"},
    )
    missing = await client.get("/v1/channels/no-such-channel", headers=headers)
    missing_threads = await client.get(
        "/v1/channels/no-such-channel/threads",
        headers=headers,
    )

    assert invalid.status_code == 422
    assert with_slug.status_code == 422
    assert missing.status_code == 404
    assert missing.json()["code"] == "channel_not_found"
    assert missing_threads.status_code == 404


async def test_thread_crud(client: httpx.AsyncClient) -> None:
    """Create, list, show, update and delete a thread by its slug."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])
    channel = await create_channel(client, headers)

    created = await create_thread(client, headers, channel["slug"])
    slug = created["slug"]

    assert created["channel_id"] == channel["id"]
    assert created["author"] == {
        "id": registered["user"]["id"],
        "name": registered["user"]["name"],
        "username": registered["user"]["username"],
    }
    assert created["assigned_to"] is None
    assert slug == "hello-world"

    listed = await client.get(
        f"/v1/channels/{channel['slug']}/threads",
        headers=headers,
    )
    shown = await client.get(f"/v1/threads/{slug}", headers=headers)
    updated = await client.put(
        f"/v1/threads/{slug}",
        headers=headers,
        json={"title": "Updated title"},
    )
    deleted = await client.delete(
        "/v1/threads/updated-title",
        headers=headers,
    )
    missing = await client.get(
        "/v1/threads/updated-title",
        headers=headers,
    )

    assert listed.status_code == 200
    assert [item["slug"] for item in listed.json()["data"]] == [slug]
    assert shown.status_code == 200
    assert shown.json()["id"] == created["id"]
    assert updated.status_code == 200
    assert updated.json()["title"] == "Updated title"
    assert updated.json()["slug"] == "updated-title"
    assert deleted.status_code == 204
    assert missing.status_code == 404
    assert missing.json()["code"] == "thread_not_found"


async def test_thread_slugs_are_generated_and_unique(
    client: httpx.AsyncClient,
) -> None:
    """Generate unique slugs from thread titles."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])
    channel = await create_channel(client, headers)

    first = await create_thread(client, headers, channel["slug"])
    second = await create_thread(client, headers, channel["slug"])

    assert first["slug"] == "hello-world"
    assert second["slug"] == "hello-world-2"


async def test_thread_requires_existing_channel_and_author(
    client: httpx.AsyncClient,
) -> None:
    """Reject threads in missing channels and edits by non-authors."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])
    channel = await create_channel(client, headers)
    thread = await create_thread(client, headers, channel["slug"])
    second = await register_user(
        client,
        name="Grace",
        email="grace@example.com",
    )
    other_headers = auth_header(second["token"])

    missing_channel = await client.post(
        "/v1/channels/no-such-channel/threads",
        headers=headers,
        json={"title": "Nowhere", "body": "Opening post"},
    )
    updated = await client.put(
        f"/v1/threads/{thread['slug']}",
        headers=other_headers,
        json={"title": "Hijacked"},
    )
    deleted = await client.delete(
        f"/v1/threads/{thread['slug']}",
        headers=other_headers,
    )

    assert missing_channel.status_code == 404
    assert missing_channel.json()["code"] == "channel_not_found"
    assert updated.status_code == 403
    assert deleted.status_code == 403


async def test_reply_crud(client: httpx.AsyncClient) -> None:
    """Create and list replies by thread slug; edit and delete by identifier."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])
    channel = await create_channel(client, headers)
    thread = await create_thread(client, headers, channel["slug"])

    created = await create_reply(client, headers, thread["slug"])
    reply_id = created["id"]

    assert created["thread_id"] == thread["id"]
    assert created["author"] == {
        "id": registered["user"]["id"],
        "name": registered["user"]["name"],
        "username": registered["user"]["username"],
    }

    listed = await client.get(
        f"/v1/threads/{thread['slug']}/replies",
        headers=headers,
    )
    shown = await client.get(f"/v1/replies/{reply_id}", headers=headers)
    updated = await client.put(
        f"/v1/replies/{reply_id}",
        headers=headers,
        json={"body": "Edited reply"},
    )
    deleted = await client.delete(
        f"/v1/replies/{reply_id}",
        headers=headers,
    )
    missing = await client.get(f"/v1/replies/{reply_id}", headers=headers)

    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()["data"]] == [reply_id]
    assert shown.status_code == 200
    assert updated.status_code == 200
    assert updated.json()["body"] == "Edited reply"
    assert updated.json()["author"]["name"] == registered["user"]["name"]
    assert deleted.status_code == 204
    assert missing.status_code == 404
    assert missing.json()["code"] == "reply_not_found"


async def test_reply_requires_existing_thread_and_author(
    client: httpx.AsyncClient,
) -> None:
    """Reject replies in missing threads and edits by non-authors."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])
    channel = await create_channel(client, headers)
    thread = await create_thread(client, headers, channel["slug"])
    reply = await create_reply(client, headers, thread["slug"])
    second = await register_user(
        client,
        name="Grace",
        email="grace@example.com",
    )
    other_headers = auth_header(second["token"])

    missing_thread = await client.post(
        "/v1/threads/no-such-thread/replies",
        headers=headers,
        json={"body": "Nowhere"},
    )
    missing_listing = await client.get(
        "/v1/threads/no-such-thread/replies",
        headers=headers,
    )
    updated = await client.put(
        f"/v1/replies/{reply['id']}",
        headers=other_headers,
        json={"body": "Hijacked"},
    )
    deleted = await client.delete(
        f"/v1/replies/{reply['id']}",
        headers=other_headers,
    )
    invalid = await client.post(
        f"/v1/threads/{thread['slug']}/replies",
        headers=headers,
        json={"body": ""},
    )

    assert missing_thread.status_code == 404
    assert missing_thread.json()["code"] == "thread_not_found"
    assert missing_listing.status_code == 404
    assert updated.status_code == 403
    assert deleted.status_code == 403
    assert invalid.status_code == 422


async def test_support_threads_visible_only_to_participants(
    client: httpx.AsyncClient,
) -> None:
    """Show support threads to the creator, agent and admins only."""
    agent = await register_user(client, email="agent@example.com")
    await _assign_role(client, agent["user"]["username"], "agent")
    owner = await register_user(client, email="owner@example.com")
    other = await register_user(client, email="other@example.com")
    owner_headers = auth_header(owner["token"])
    other_headers = auth_header(other["token"])
    channel = await create_channel(client, owner_headers, name="Support")

    thread = await create_thread(
        client,
        owner_headers,
        channel["slug"],
        title="Refund",
    )
    assert thread["assigned_to"] == {
        "id": agent["user"]["id"],
        "name": agent["user"]["name"],
        "username": agent["user"]["username"],
    }

    listed = await client.get(
        f"/v1/channels/{channel['slug']}/threads",
        headers=other_headers,
    )
    hidden = await client.get(
        f"/v1/threads/{thread['slug']}",
        headers=other_headers,
    )
    hidden_replies = await client.get(
        f"/v1/threads/{thread['slug']}/replies",
        headers=other_headers,
    )
    owner_view = await client.get(
        f"/v1/threads/{thread['slug']}",
        headers=owner_headers,
    )

    assert listed.status_code == 200
    assert listed.json()["data"] == []
    assert hidden.status_code == 404
    assert hidden_replies.status_code == 404
    assert owner_view.status_code == 200


async def _assign_role(
    client: httpx.AsyncClient,
    username: str,
    slug: str,
) -> None:
    """Replace a user's roles with the single role ``slug``."""
    headers = await admin_headers(client)
    roles = await client.get("/v1/roles", headers=headers)
    role_id = next(
        item["id"] for item in roles.json()["data"] if item["slug"] == slug
    )
    response = await client.put(
        f"/v1/users/{username}/roles",
        headers=headers,
        json={"role_ids": [role_id]},
    )
    assert response.status_code == 200


async def test_channel_listing_is_paginated(client: httpx.AsyncClient) -> None:
    """Return one page of channels and reject out-of-range windows."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])
    first = await create_channel(client, headers, name="First")
    second = await create_channel(client, headers, name="Second")

    page = await client.get(
        "/v1/channels",
        headers=headers,
        params={"limit": 1, "offset": 1},
    )
    too_large = await client.get(
        "/v1/channels",
        headers=headers,
        params={"limit": 101},
    )
    too_small = await client.get(
        "/v1/channels",
        headers=headers,
        params={"limit": 0},
    )

    assert page.status_code == 200
    assert [item["slug"] for item in page.json()["data"]] == [second["slug"]]
    assert first["slug"] != second["slug"]
    assert too_large.status_code == 422
    assert too_small.status_code == 422
