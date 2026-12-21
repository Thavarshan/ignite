"""Integration tests for AI workflow runs."""

from collections.abc import Iterator
from uuid import uuid4

import httpx
import pytest
from fastapi import FastAPI

from ignite.app.foundation.loader import load_config
from ignite.app.queue.drivers import DatabaseQueue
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


@pytest.fixture
def two_runs_a_day(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Allow each user two workflow runs per window."""
    monkeypatch.setenv("AI_QUOTA_MAX_RUNS", "2")
    load_config.cache_clear()
    yield
    monkeypatch.undo()
    load_config.cache_clear()


@pytest.mark.usefixtures("two_runs_a_day")
async def test_workflow_runs_stop_at_the_users_allowance(
    client: httpx.AsyncClient,
) -> None:
    """Answer 429 with Retry-After once a user has used their runs."""
    mine = auth_header((await register_user(client))["token"])
    theirs = auth_header(
        (
            await register_user(
                client,
                name="Grace",
                email="grace@example.com",
            )
        )["token"],
    )

    async def start(headers: dict[str, str], key: str) -> httpx.Response:
        return await client.post(
            "/v1/workflows/runs",
            headers={**headers, "Idempotency-Key": key},
            json={"prompt": "Summarize"},
        )

    first = await start(mine, "a")
    second = await start(mine, "b")
    replay = await start(mine, "a")
    refused = await start(mine, "c")
    other_user = await start(theirs, "a")

    assert [first.status_code, second.status_code] == [202, 202]
    assert replay.status_code == 202
    assert replay.json()["run_id"] == first.json()["run_id"]
    assert refused.status_code == 429
    assert refused.json()["code"] == "quota_exceeded"
    assert refused.headers["Retry-After"] == "86400"
    assert other_user.status_code == 202


async def test_workflow_run_reports_token_usage(
    client: httpx.AsyncClient,
) -> None:
    """Include the token counts, empty until the run has finished."""
    headers = auth_header((await register_user(client))["token"])
    started = await client.post(
        "/v1/workflows/runs",
        headers=headers,
        json={"prompt": "Summarize"},
    )

    shown = await client.get(
        f"/v1/workflows/runs/{started.json()['run_id']}",
        headers=headers,
    )

    assert shown.json()["input_tokens"] is None
    assert shown.json()["output_tokens"] is None
