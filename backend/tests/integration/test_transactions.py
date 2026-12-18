"""Integration tests for request transactions and the event outbox."""

from typing import Any

import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from ignite.app.models.outbox_event import OutboxEventRecord
from ignite.app.models.user import User
from tests.integration.helpers import register_user

NEW_USER = {
    "name": "Ghost",
    "email": "ghost@example.com",
    "password": "password123",
}


async def _count(engine: AsyncEngine, model: type, *where: Any) -> int:
    """Count rows of ``model`` that match ``where``."""
    async with AsyncSession(engine) as check:
        result = await check.execute(
            select(func.count()).select_from(model).where(*where),
        )
        return int(result.scalar_one())


async def test_a_failed_request_rolls_back_everything_it_wrote(
    client: httpx.AsyncClient,
    engine: AsyncEngine,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Leave no user and no stored event behind when registration fails."""

    async def fail_after_the_user_exists(*_: object, **__: object) -> None:
        message = "role assignment failed"
        raise ValueError(message)

    monkeypatch.setattr(
        "ignite.app.services.auth.assign_predefined_role",
        fail_after_the_user_exists,
    )

    with pytest.raises(ValueError, match="role assignment failed"):
        await client.post("/v1/register", json=NEW_USER)

    assert await _count(engine, User, User.email == NEW_USER["email"]) == 0
    assert await _count(engine, OutboxEventRecord) == 0


async def test_a_domain_error_rolls_back_too(
    client: httpx.AsyncClient,
    engine: AsyncEngine,
) -> None:
    """Persist nothing for a request that is refused with a 4xx."""
    await register_user(client)
    before = await _count(engine, OutboxEventRecord)

    duplicate = await client.post(
        "/v1/register",
        json={**NEW_USER, "email": "ada@example.com"},
    )

    assert duplicate.status_code == 422
    assert await _count(engine, OutboxEventRecord) == before


async def test_events_are_stored_with_the_change_and_delivered(
    client: httpx.AsyncClient,
    engine: AsyncEngine,
) -> None:
    """Store the registration event in the outbox, marked delivered."""
    response = await client.post("/v1/register", json=NEW_USER)

    assert response.status_code == 201
    async with AsyncSession(engine) as check:
        stored = (
            await check.scalars(
                select(OutboxEventRecord).where(
                    OutboxEventRecord.name == "UserRegistered",
                ),
            )
        ).all()
    assert len(stored) == 1
    assert stored[0].payload["email"] == NEW_USER["email"]
    assert stored[0].delivered_at is not None
    assert stored[0].attempts == 0
