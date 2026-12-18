"""SQLAlchemy thread repository.

This module implements the sQLAlchemy thread repository.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import func, or_, select

from ignite.app.contracts.thread_repository import ThreadRepository
from ignite.app.models.thread import Thread
from ignite.app.repositories.pagination import paginate
from ignite.app.repositories.repository import Repository

if TYPE_CHECKING:
    from ignite.app.pagination.page import Page


ASSIGNMENT_LOCK_NAMESPACE = 7301
"""First key of the advisory lock taken while assigning support threads."""


class SqlThreadRepository(Repository[Thread], ThreadRepository):
    """SQLAlchemy persistence operations for threads.

    Implements the thread repository contract on the request-scoped session.
    """

    model = Thread

    async def find_by_slug(self, slug: str) -> Thread | None:
        """Return the thread with ``slug`` or ``None``.

        Args:
            slug: Slug to look up.

        Returns:
            The thread with ``slug`` or ``None``.
        """
        result = await self.session.scalars(
            select(Thread).where(Thread.slug == slug),
        )
        return result.one_or_none()

    async def slug_exists(self, slug: str) -> bool:
        """Report whether ``slug`` is already taken.

        Args:
            slug: Slug to look up.

        Returns:
            Whether the condition holds.
        """
        return await self.find_by_slug(slug) is not None

    async def for_channel(
        self,
        channel_id: int,
        *,
        page: Page | None = None,
        visible_to: int | None = None,
    ) -> list[Thread]:
        """Return the threads in the channel with ``channel_id``.

        Args:
            channel_id: Identifier of the channel.
            page: Window to return, or ``None`` for every thread.
            visible_to: Identifier of a user who may only see the threads
                they opened or were assigned, or ``None`` for every thread.

        Returns:
            The threads in the channel visible to the user, newest first.
        """
        statement = select(Thread).where(Thread.channel_id == channel_id)
        if visible_to is not None:
            statement = statement.where(
                or_(
                    Thread.user_id == visible_to,
                    Thread.assigned_to_id == visible_to,
                ),
            )
        statement = paginate(
            statement.order_by(Thread.created_at.desc(), Thread.id.desc()),
            page,
        )
        result = await self.session.scalars(statement)
        return list(result.all())

    async def lock_assignments(self, channel_id: int) -> None:
        """Serialize assignment decisions for the channel until commit.

        Args:
            channel_id: Identifier of the channel.
        """
        await self.session.execute(
            select(
                func.pg_advisory_xact_lock(
                    ASSIGNMENT_LOCK_NAMESPACE, channel_id
                ),
            ),
        )

    async def assignment_counts(self, channel_id: int) -> dict[int, int]:
        """Return how many threads in the channel each user is assigned.

        Args:
            channel_id: Identifier of the channel.

        Returns:
            Assigned thread count keyed by user identifier.
        """
        result = await self.session.execute(
            select(Thread.assigned_to_id, func.count(Thread.id))
            .where(
                Thread.channel_id == channel_id,
                Thread.assigned_to_id.is_not(None),
            )
            .group_by(Thread.assigned_to_id),
        )
        return {
            int(user_id): int(count)
            for user_id, count in result.all()
            if user_id is not None
        }
