"""Tests for support channel scoping, agent balancing and slug locking."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from ignite.app.exceptions import ThreadNotFoundError
from ignite.app.models.thread import Thread
from ignite.app.repositories.role import SqlRoleRepository
from ignite.app.support.support_threads import (
    SUPPORT_CHANNEL_SLUG,
    can_view_support_thread,
)
from tests.unit.fakes import (
    RecordingDispatcher,
    build_channel_service,
    build_reply_service,
    build_role_service,
    build_thread_service,
    build_user_service,
)

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncEngine

    from ignite.app.models.user import User


async def create_user(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
    email: str,
    roles: list[str],
) -> User:
    """Persist a user holding the roles with the given slugs."""
    users = build_user_service(session, dispatcher)
    user = await users.create(
        name=email.split("@", maxsplit=1)[0],
        email=email,
        password="password123",
    )
    role_repository = SqlRoleRepository(session)
    role_ids: list[int] = []
    for slug in roles:
        role = await role_repository.find_by_slug(slug)
        if role is None:
            role = await build_role_service(session).create(name=slug)
        role_ids.append(role.id)
    await build_role_service(session).sync_roles(user.id, role_ids)
    return user


async def create_support_channel(
    session: AsyncSession,
    owner_id: int,
) -> int:
    """Create the reserved support channel and return its identifier."""
    channel = await build_channel_service(session).create(
        name="Support",
        user_id=owner_id,
    )
    assert channel.slug == SUPPORT_CHANNEL_SLUG
    return channel.id


def test_can_view_support_thread_rules() -> None:
    """Allow the creator, assigned agent and admins to view a thread."""
    thread = Thread(user_id=1, assigned_to_id=2)

    assert can_view_support_thread(thread, 1, {"user"})
    assert can_view_support_thread(thread, 2, {"agent"})
    assert can_view_support_thread(thread, 3, {"admin"})
    assert not can_view_support_thread(thread, 4, {"user"})
    assert not can_view_support_thread(thread, 4, {"agent"})


def test_unassigned_support_thread_visible_only_to_creator() -> None:
    """Hide an unassigned support thread from everyone but its creator."""
    thread = Thread(user_id=1, assigned_to_id=None)

    assert can_view_support_thread(thread, 1, {"user"})
    assert not can_view_support_thread(thread, 2, {"agent"})


async def test_support_threads_balance_across_agents(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Assign each new support thread to the least-loaded agent."""
    owner = await create_user(session, dispatcher, "ada@example.com", [])
    first = await create_user(session, dispatcher, "ann@example.com", ["agent"])
    second = await create_user(
        session, dispatcher, "bob@example.com", ["agent"]
    )
    channel_id = await create_support_channel(session, owner.id)
    service = build_thread_service(session)

    assigned: list[int | None] = []
    for index in range(3):
        thread = await service.create(
            channel_id=channel_id,
            user_id=owner.id,
            title=f"Issue {index}",
            body="Help please",
        )
        assigned.append(thread.assigned_to_id)

    assert assigned == [first.id, second.id, first.id]


async def test_support_thread_unassigned_without_agents(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Leave a support thread unassigned when no agent exists."""
    owner = await create_user(session, dispatcher, "ada@example.com", [])
    channel_id = await create_support_channel(session, owner.id)

    thread = await build_thread_service(session).create(
        channel_id=channel_id,
        user_id=owner.id,
        title="Lonely",
        body="Anyone there?",
    )

    assert thread.assigned_to_id is None


async def test_support_threads_scoped_to_participants(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Hide support threads and replies from non-participants."""
    owner = await create_user(session, dispatcher, "ada@example.com", [])
    agent = await create_user(session, dispatcher, "ann@example.com", ["agent"])
    other = await create_user(session, dispatcher, "bob@example.com", [])
    admin = await create_user(
        session,
        dispatcher,
        "root@example.com",
        ["admin"],
    )
    channel_id = await create_support_channel(session, owner.id)
    threads = build_thread_service(session)
    replies = build_reply_service(session)
    thread = await threads.create(
        channel_id=channel_id,
        user_id=owner.id,
        title="Refund",
        body="Where is my money?",
    )
    reply = await replies.create(
        thread_id=thread.id,
        user_id=owner.id,
        body="Still waiting",
    )

    assert [item.id for item in await threads.list(channel_id, owner.id)] == [
        thread.id,
    ]
    assert await threads.get(thread.id, agent.id) is thread
    assert await threads.get(thread.id, admin.id) is thread
    assert await threads.list(channel_id, other.id) == []
    assert await replies.list(thread.id, admin.id) == [reply]
    assert await replies.get(reply.id, agent.id) is reply

    with pytest.raises(ThreadNotFoundError):
        await threads.get(thread.id, other.id)
    with pytest.raises(ThreadNotFoundError):
        await replies.list(thread.id, other.id)
    with pytest.raises(ThreadNotFoundError):
        await replies.create(
            thread_id=thread.id,
            user_id=other.id,
            body="Intruding",
        )


async def test_threads_outside_support_visible_to_everyone(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Keep threads in ordinary channels visible to every user."""
    owner = await create_user(session, dispatcher, "ada@example.com", [])
    other = await create_user(session, dispatcher, "bob@example.com", [])
    channel = await build_channel_service(session).create(
        name="General",
        user_id=owner.id,
    )
    threads = build_thread_service(session)
    thread = await threads.create(
        channel_id=channel.id,
        user_id=owner.id,
        title="Hello",
        body="World",
    )

    assert await threads.get(thread.id, other.id) is thread
    assert await threads.list(channel.id, other.id) == [thread]


async def test_support_channel_slug_is_locked(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Keep the support slug when the channel is renamed."""
    owner = await create_user(session, dispatcher, "ada@example.com", [])
    channel_id = await create_support_channel(session, owner.id)
    service = build_channel_service(session)

    renamed = await service.update(channel_id, name="Help Desk")

    assert renamed.name == "Help Desk"
    assert renamed.slug == SUPPORT_CHANNEL_SLUG


async def test_concurrent_support_threads_do_not_pick_the_same_agent(
    engine: AsyncEngine,
    dispatcher: RecordingDispatcher,
) -> None:
    """Make a second request wait for the first and count its thread."""
    async with AsyncSession(engine, expire_on_commit=False) as setup:
        owner = await create_user(setup, dispatcher, "ada@example.com", [])
        await create_user(setup, dispatcher, "ann@example.com", ["agent"])
        await create_user(setup, dispatcher, "bob@example.com", ["agent"])
        channel_id = await create_support_channel(setup, owner.id)
        await setup.commit()

    async def open_thread(session: AsyncSession, title: str) -> int | None:
        thread = await build_thread_service(session).create(
            channel_id=channel_id,
            user_id=owner.id,
            title=title,
            body="Help please",
        )
        return thread.assigned_to_id

    async with (
        AsyncSession(engine, expire_on_commit=False) as first,
        AsyncSession(engine, expire_on_commit=False) as second,
    ):
        first_agent = await open_thread(first, "One")
        waiting = asyncio.create_task(open_thread(second, "Two"))
        await asyncio.sleep(0.3)
        assert not waiting.done()

        await first.commit()
        second_agent = await asyncio.wait_for(waiting, timeout=5)
        await second.commit()

    assert first_agent is not None
    assert second_agent is not None
    assert first_agent != second_agent
