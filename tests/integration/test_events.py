"""Integration tests for domain event wiring."""

import httpx
from structlog.testing import capture_logs

from tests.integration.helpers import admin_headers, register_user


async def test_registration_triggers_event_listeners(
    client: httpx.AsyncClient,
) -> None:
    """Send mail, notifications and broadcasts when a user registers."""
    with capture_logs() as logs:
        await register_user(client)

    event_names = {entry["event"] for entry in logs}

    assert "job_dispatched" in event_names
    assert "notification_sent" in event_names
    assert "event_broadcast" in event_names
    assert "user_event" in event_names


async def test_logout_triggers_logout_event(
    client: httpx.AsyncClient,
) -> None:
    """Emit a logout event when an authenticated user logs out."""
    body = await register_user(client)
    headers = {"Authorization": f"Bearer {body['token']}"}

    with capture_logs() as logs:
        response = await client.post("/v1/logout", headers=headers)

    assert response.status_code == 204
    assert any(entry.get("event_name") == "UserLoggedOut" for entry in logs)


async def test_forum_and_role_creation_trigger_listeners(
    client: httpx.AsyncClient,
) -> None:
    """Log and broadcast channel and role lifecycle events."""
    await register_user(client)

    with capture_logs() as logs:
        channel = await client.post(
            "/v1/channels",
            headers=await admin_headers(client),
            json={"name": "General"},
        )
        role = await client.post(
            "/v1/roles",
            headers=await admin_headers(client),
            json={"name": "Editor"},
        )

    assert channel.status_code == 201
    assert role.status_code == 201
    event_names = {entry["event"] for entry in logs}
    assert "channel_event" in event_names
    assert "role_event" in event_names
    assert "event_broadcast" in event_names
    broadcasts = {
        entry.get("event_name")
        for entry in logs
        if entry["event"] == "event_broadcast"
    }
    assert broadcasts == {"ChannelCreated", "RoleCreated"}
