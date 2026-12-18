"""Support ticket scoping helpers.

This module implements the visibility rule for threads in the
reserved support channel: only the user who opened the thread,
the agent assigned to it, and administrators may see them.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.enums.role import Role

if TYPE_CHECKING:
    from collections.abc import Iterable

    from ignite.app.contracts.channel_repository import ChannelRepository
    from ignite.app.contracts.role_repository import RoleRepository
    from ignite.app.contracts.thread_repository import ThreadRepository
    from ignite.app.models.thread import Thread

SUPPORT_CHANNEL_SLUG = "support"


def can_view_support_thread(
    thread: Thread,
    user_id: int,
    role_slugs: Iterable[str],
) -> bool:
    """Return whether ``user_id`` may view a support thread.

    Args:
        thread: Support thread being viewed.
        user_id: Identifier of the viewing user.
        role_slugs: Slugs of the roles assigned to the user.

    Returns:
        Whether the user opened the thread, is the assigned
        agent, or is an administrator.
    """
    return Role.ADMIN.value in role_slugs or user_id in (
        thread.user_id,
        thread.assigned_to_id,
    )


async def is_thread_visible(
    thread: Thread,
    user_id: int,
    channels: ChannelRepository,
    roles: RoleRepository,
) -> bool:
    """Return whether ``user_id`` may view ``thread``.

    Threads outside the support channel are visible to every user.

    Args:
        thread: Thread being viewed.
        user_id: Identifier of the viewing user.
        channels: Channel repository.
        roles: Role repository.

    Returns:
        Whether the user may view the thread.
    """
    channel = await channels.find(thread.channel_id)
    if channel is None or channel.slug != SUPPORT_CHANNEL_SLUG:
        return True
    slugs = {role.slug for role in await roles.for_user(user_id)}
    return can_view_support_thread(thread, user_id, slugs)


async def least_loaded_agent(
    channel_id: int,
    threads: ThreadRepository,
    roles: RoleRepository,
) -> int | None:
    """Return the agent with the fewest support threads assigned.

    Takes a lock held until the transaction ends, so concurrent requests count
    each other's threads instead of choosing the same agent.

    Ties are broken by the lowest user identifier. Returns ``None``
    when no agent exists, leaving the new thread unassigned.

    Args:
        channel_id: Identifier of the support channel.
        threads: Thread repository.
        roles: Role repository.

    Returns:
        Identifier of the least-loaded agent, or ``None``.
    """
    agent_ids = await roles.user_ids_for_slug(Role.AGENT.value)
    if not agent_ids:
        return None
    await threads.lock_assignments(channel_id)
    counts = await threads.assignment_counts(channel_id)
    return min(
        agent_ids,
        key=lambda agent_id: (counts.get(agent_id, 0), agent_id),
    )
