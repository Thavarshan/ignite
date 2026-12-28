"""Integration coverage for the single-tenant knowledge management API."""

import httpx

from tests.integration.helpers import admin_headers, auth_header, register_user


async def test_knowledge_source_versions_permissions_and_deletion(
    client: httpx.AsyncClient,
) -> None:
    """Manage text sources, preserve versions, and cascade on source removal."""
    headers = await admin_headers(client)
    user = await register_user(client)
    user_headers = auth_header(user["token"])
    agent = await register_user(
        client,
        name="Support Agent",
        email="agent@example.com",
    )
    roles = await client.get("/v1/roles", headers=headers)
    agent_role_id = next(
        role["id"] for role in roles.json()["data"] if role["slug"] == "agent"
    )
    assigned = await client.put(
        f"/v1/users/{agent['user']['username']}/roles",
        headers=headers,
        json={"role_ids": [agent_role_id]},
    )
    assert assigned.status_code == 200
    agent_headers = auth_header(agent["token"])

    base = await client.get("/v1/knowledge/base", headers=user_headers)
    agent_base = await client.get("/v1/knowledge/base", headers=agent_headers)
    denied_create = await client.post(
        "/v1/knowledge/sources",
        headers=user_headers,
        json={
            "name": "Internal guide",
            "source_type": "manual",
            "content": "Only administrators can register content.",
            "content_type": "text/markdown",
        },
    )
    assert base.status_code == 403
    assert agent_base.status_code == 200
    assert agent_base.json()["id"] == 1
    assert denied_create.status_code == 403

    updated_base = await client.put(
        "/v1/knowledge/base",
        headers=headers,
        json={
            "name": "Support library",
            "description": "Approved policies and product guides.",
        },
    )
    assert updated_base.status_code == 200
    assert updated_base.json()["name"] == "Support library"

    created = await client.post(
        "/v1/knowledge/sources",
        headers=headers,
        json={
            "name": "Refund policy",
            "source_type": "manual",
            "content": "Refunds are accepted within 30 days.",
            "content_type": "text/markdown",
        },
    )
    assert created.status_code == 201
    source = created.json()
    assert source["status"] == "ready"
    assert source["version"] == 1
    assert source["document_count"] == 1

    first_documents = await client.get(
        f"/v1/knowledge/sources/{source['id']}/documents",
        headers=headers,
    )
    first_document = first_documents.json()["data"][0]
    assert first_document["content"] == "Refunds are accepted within 30 days."
    assert first_document["checksum"] == source["checksum"]
    assert first_document["metadata"]["source_type"] == "manual"

    changed = await client.put(
        f"/v1/knowledge/sources/{source['id']}",
        headers=headers,
        json={"content": "Refunds are accepted within 45 days."},
    )
    assert changed.status_code == 200
    assert changed.json()["version"] == 2
    assert changed.json()["document_count"] == 2

    duplicate = await client.put(
        f"/v1/knowledge/sources/{source['id']}",
        headers=headers,
        json={"content": "Refunds are accepted within 30 days."},
    )
    assert duplicate.status_code == 200
    assert duplicate.json()["document_count"] == 2

    disabled = await client.put(
        f"/v1/knowledge/sources/{source['id']}/enabled",
        headers=headers,
        json={"enabled": False},
    )
    assert disabled.json()["enabled"] is False
    assert disabled.json()["status"] == "disabled"

    enabled = await client.put(
        f"/v1/knowledge/sources/{source['id']}/enabled",
        headers=headers,
        json={"enabled": True},
    )
    assert enabled.json()["enabled"] is True
    assert enabled.json()["status"] == "ready"

    deleted = await client.delete(
        f"/v1/knowledge/sources/{source['id']}",
        headers=headers,
    )
    missing = await client.get(
        f"/v1/knowledge/sources/{source['id']}",
        headers=headers,
    )
    assert deleted.status_code == 204
    assert missing.status_code == 404


async def test_knowledge_source_read_and_metadata_update(
    client: httpx.AsyncClient,
) -> None:
    """Allow authorized readers to inspect and rename registered sources."""
    headers = await admin_headers(client)
    agent = await register_user(
        client,
        name="Support Agent",
        email="knowledge-agent@example.com",
    )
    roles = await client.get("/v1/roles", headers=headers)
    agent_role_id = next(
        role["id"] for role in roles.json()["data"] if role["slug"] == "agent"
    )
    assigned = await client.put(
        f"/v1/users/{agent['user']['username']}/roles",
        headers=headers,
        json={"role_ids": [agent_role_id]},
    )
    assert assigned.status_code == 200
    agent_headers = auth_header(agent["token"])
    created = await client.post(
        "/v1/knowledge/sources",
        headers=headers,
        json={
            "name": "Refund policy",
            "source_type": "manual",
            "content": "Refunds are accepted within 30 days.",
            "content_type": "text/markdown",
        },
    )
    source_id = created.json()["id"]

    listed = await client.get(
        "/v1/knowledge/sources",
        headers=agent_headers,
    )
    shown = await client.get(
        f"/v1/knowledge/sources/{source_id}",
        headers=agent_headers,
    )
    renamed = await client.put(
        f"/v1/knowledge/sources/{source_id}",
        headers=headers,
        json={"name": "Refund terms"},
    )

    assert listed.status_code == 200
    assert listed.json()["data"][0]["id"] == source_id
    assert shown.status_code == 200
    assert shown.json()["name"] == "Refund policy"
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "Refund terms"
    assert renamed.json()["version"] == 1


async def test_registered_url_waits_for_explicit_sync(
    client: httpx.AsyncClient,
) -> None:
    """A registered URL is not fetched until an explicit refresh request."""
    headers = await admin_headers(client)
    created = await client.post(
        "/v1/knowledge/sources",
        headers=headers,
        json={
            "name": "Public handbook",
            "source_type": "url",
            "origin_uri": "https://docs.example.test/help",
        },
    )
    assert created.status_code == 201
    assert created.json()["status"] == "pending"
    assert created.json()["document_count"] == 0

    updated = await client.put(
        f"/v1/knowledge/sources/{created.json()['id']}",
        headers=headers,
        json={"origin_uri": "https://docs.example.test/updated"},
    )
    assert updated.status_code == 200
    assert updated.json()["version"] == 2
    assert updated.json()["status"] == "pending"

    refreshed = await client.post(
        f"/v1/knowledge/sources/{created.json()['id']}/refresh",
        headers=headers,
    )
    assert refreshed.status_code == 202
    assert refreshed.json()["status"] == "pending"
    assert refreshed.json()["origin_uri"] == "https://docs.example.test/updated"


async def test_knowledge_source_input_validation(
    client: httpx.AsyncClient,
) -> None:
    """Reject unsupported source content while accepting plain-text uploads."""
    headers = await admin_headers(client)
    invalid_inputs = [
        {"name": "Empty", "source_type": "manual", "content": "  "},
        {
            "name": "Missing upload",
            "source_type": "upload",
            "content_type": "text/plain",
        },
        {
            "name": "Binary upload",
            "source_type": "upload",
            "content": "not a text document",
            "content_type": "application/pdf",
        },
        {
            "name": "Fetched content",
            "source_type": "url",
            "origin_uri": "https://docs.example.test/help",
            "content": "Content must be ingested later.",
        },
    ]

    for source_input in invalid_inputs:
        response = await client.post(
            "/v1/knowledge/sources",
            headers=headers,
            json=source_input,
        )
        assert response.status_code == 422

    uploaded = await client.post(
        "/v1/knowledge/sources",
        headers=headers,
        json={
            "name": "Plain-text guide",
            "source_type": "upload",
            "content": "Approved text.",
            "content_type": "text/plain",
        },
    )
    assert uploaded.status_code == 201
    assert uploaded.json()["status"] == "ready"
    documents = await client.get(
        f"/v1/knowledge/sources/{uploaded.json()['id']}/documents",
        headers=headers,
    )
    assert documents.json()["data"][0]["content"] == "Approved text."
