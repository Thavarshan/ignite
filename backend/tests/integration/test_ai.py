"""Integration tests for AI workflow runs."""

from uuid import uuid4

import httpx
from fastapi import FastAPI

from ignite.app.queue.database_queue import DatabaseQueue
from tests.integration.helpers import auth_header, register_user


async def test_workflow_run_is_queued(
    client: httpx.AsyncClient,
    application: FastAPI,
) -> None:
    """Queue a workflow run and read it back while queued."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])

    response = await client.post(
        "/v1/workflows/runs",
        headers=headers,
        json={"prompt": "Summarize Ignite"},
    )

    assert response.status_code == 202
    run_id = response.json()["run_id"]
    queue = await application.state.container.get(DatabaseQueue)
    assert await queue.size("ai") == 1

    shown = await client.get(f"/v1/workflows/runs/{run_id}", headers=headers)

    assert shown.status_code == 200
    assert shown.json()["status"] == "queued"
    assert shown.json()["prompt"] == "Summarize Ignite"


async def test_workflow_runs_lists_only_own_runs(
    client: httpx.AsyncClient,
) -> None:
    """List the authenticated user's runs, newest first, without others'."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])
    first = await client.post(
        "/v1/workflows/runs",
        headers=headers,
        json={"prompt": "First"},
    )
    second = await client.post(
        "/v1/workflows/runs",
        headers=headers,
        json={"prompt": "Second"},
    )
    other = await register_user(
        client,
        name="Grace",
        email="grace@example.com",
    )
    await client.post(
        "/v1/workflows/runs",
        headers=auth_header(other["token"]),
        json={"prompt": "Not mine"},
    )

    response = await client.get("/v1/workflows/runs", headers=headers)

    assert response.status_code == 200
    prompts = [run["prompt"] for run in response.json()["data"]]
    assert prompts == ["Second", "First"]
    assert response.json()["data"][0]["run_id"] == second.json()["run_id"]
    assert response.json()["data"][1]["run_id"] == first.json()["run_id"]


async def test_workflow_runs_requires_authentication(
    client: httpx.AsyncClient,
) -> None:
    """Reject workflow run listings without a bearer token."""
    response = await client.get("/v1/workflows/runs")

    assert response.status_code == 401


async def test_workflow_run_requires_ownership(
    client: httpx.AsyncClient,
) -> None:
    """Forbid reading another user's run and 404 unknown runs."""
    registered = await register_user(client)
    headers = auth_header(registered["token"])
    created = await client.post(
        "/v1/workflows/runs",
        headers=headers,
        json={"prompt": "Summarize Ignite"},
    )
    run_id = created.json()["run_id"]

    other = await register_user(
        client,
        name="Grace",
        email="grace@example.com",
    )
    other_headers = auth_header(other["token"])

    forbidden = await client.get(
        f"/v1/workflows/runs/{run_id}",
        headers=other_headers,
    )
    missing = await client.get(
        f"/v1/workflows/runs/{uuid4()}",
        headers=headers,
    )

    assert forbidden.status_code == 403
    assert missing.status_code == 404


async def test_workflow_run_requires_authentication(
    client: httpx.AsyncClient,
) -> None:
    """Reject workflow runs without a bearer token."""
    response = await client.post(
        "/v1/workflows/runs",
        json={"prompt": "Summarize Ignite"},
    )

    assert response.status_code == 401
