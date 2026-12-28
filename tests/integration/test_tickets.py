"""Integration tests for support ticket endpoints and privacy boundaries."""

import httpx

from tests.integration.helpers import admin_headers, auth_header, register_user


async def test_customer_tickets_are_owned_and_have_private_conversations(
    client: httpx.AsyncClient,
) -> None:
    """Customers see only their tickets and never receive internal notes."""
    customer = await register_user(client)
    customer_headers = auth_header(customer["token"])
    ticket_response = await client.post(
        "/v1/tickets",
        headers=customer_headers,
        json={
            "title": "Delayed delivery",
            "body": "My order has not arrived.",
            "category": "shipping",
        },
    )
    ticket = ticket_response.json()
    other = await register_user(
        client,
        name="Grace",
        email="grace@example.com",
    )
    other_headers = auth_header(other["token"])

    assert ticket_response.status_code == 201
    assert ticket["number"] == ticket["id"]
    assert ticket["status"] == "open"
    assert ticket["priority"] == "normal"

    hidden = await client.get(
        f"/v1/tickets/{ticket['id']}",
        headers=other_headers,
    )
    messages = await client.get(
        f"/v1/tickets/{ticket['id']}/messages",
        headers=customer_headers,
    )
    history = await client.get(
        f"/v1/tickets/{ticket['id']}/history",
        headers=customer_headers,
    )

    assert hidden.status_code == 403
    assert messages.status_code == 200
    assert [item["body"] for item in messages.json()["data"]] == [
        "My order has not arrived.",
    ]
    assert messages.json()["data"][0]["is_internal"] is False
    assert history.status_code == 200
    assert [
        (item["from_status"], item["to_status"])
        for item in history.json()["data"]
    ] == [(None, "open")]


async def test_opening_ticket_is_recorded_in_requester_activity(
    client: httpx.AsyncClient,
) -> None:
    """Record a safe ticket-created activity for the requester."""
    customer = await register_user(client)
    headers = auth_header(customer["token"])
    created = await client.post(
        "/v1/tickets",
        headers=headers,
        json={
            "title": "Cannot access my account",
            "body": "The private opening message.",
        },
    )

    activity = await client.get(
        f"/v1/users/{customer['user']['username']}/activity",
        headers=headers,
    )
    assert created.status_code == 201
    assert activity.status_code == 200
    entries = activity.json()["data"]
    ticket_activity = next(
        entry
        for entry in entries
        if entry["action"] == "support.ticket_created"
    )
    assert ticket_activity["details"] == {"title": "Cannot access my account"}
    assert "The private opening message." not in activity.text


async def test_agent_claims_ticket_and_private_notes_stay_hidden(
    client: httpx.AsyncClient,
) -> None:
    """Agents can claim queue tickets and add notes hidden from customers."""
    customer = await register_user(client)
    customer_headers = auth_header(customer["token"])
    created = await client.post(
        "/v1/tickets",
        headers=customer_headers,
        json={"title": "Cannot reset password", "body": "Reset link expired."},
    )
    agent = await register_user(
        client,
        name="Grace",
        email="grace@example.com",
    )
    await assign_role(client, agent["user"]["username"], "agent")
    agent_headers = auth_header(agent["token"])

    queue = await client.get("/v1/tickets", headers=agent_headers)
    assert [item["id"] for item in queue.json()["data"]] == [
        created.json()["id"],
    ]

    claim = await client.patch(
        f"/v1/tickets/{created.json()['id']}",
        headers=agent_headers,
        json={"assigned_to_id": agent["user"]["id"]},
    )
    note = await client.post(
        f"/v1/tickets/{created.json()['id']}/messages",
        headers=agent_headers,
        json={"body": "Verify the reset-token expiry.", "is_internal": True},
    )
    customer_messages = await client.get(
        f"/v1/tickets/{created.json()['id']}/messages",
        headers=customer_headers,
    )
    agent_messages = await client.get(
        f"/v1/tickets/{created.json()['id']}/messages",
        headers=agent_headers,
    )

    assert claim.status_code == 200
    assert claim.json()["assigned_to"]["id"] == agent["user"]["id"]
    assert note.status_code == 201
    assert [item["body"] for item in customer_messages.json()["data"]] == [
        "Reset link expired.",
    ]
    assert len(agent_messages.json()["data"]) == 2
    assert agent_messages.json()["data"][1]["is_internal"] is True


async def test_administrator_can_claim_an_unassigned_ticket(
    client: httpx.AsyncClient,
) -> None:
    """Allow an administrator to become the assignee of a queue ticket."""
    customer = await register_user(client)
    created = await client.post(
        "/v1/tickets",
        headers=auth_header(customer["token"]),
        json={"title": "Need account assistance", "body": "Please help."},
    )
    administrator_headers = await admin_headers(client)
    administrator = await client.get("/v1/me", headers=administrator_headers)

    claim = await client.patch(
        f"/v1/tickets/{created.json()['id']}",
        headers=administrator_headers,
        json={"assigned_to_id": administrator.json()["id"]},
    )

    assert claim.status_code == 200
    assert claim.json()["assigned_to"]["id"] == administrator.json()["id"]


async def test_customer_can_reply_publicly_but_cannot_add_private_note(
    client: httpx.AsyncClient,
) -> None:
    """Block customer attempts to create internal notes."""
    customer = await register_user(client)
    headers = auth_header(customer["token"])
    created = await client.post(
        "/v1/tickets",
        headers=headers,
        json={
            "title": "Billing question",
            "body": "Please explain this charge.",
        },
    )
    ticket_id = created.json()["id"]

    public_reply = await client.post(
        f"/v1/tickets/{ticket_id}/messages",
        headers=headers,
        json={"body": "Here is more detail."},
    )
    private_note = await client.post(
        f"/v1/tickets/{ticket_id}/messages",
        headers=headers,
        json={"body": "Do not show this.", "is_internal": True},
    )

    assert public_reply.status_code == 201
    assert private_note.status_code == 403


async def assign_role(
    client: httpx.AsyncClient,
    username: str,
    slug: str,
) -> None:
    """Replace a user's roles with one seeded role."""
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
