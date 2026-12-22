"""Activity timeline manager contract.

Defines the operations available to write and read user activity.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence
    from datetime import datetime
    from uuid import UUID

    from ignite.app.pagination.page import Page


class ActivityEntry(Protocol):
    """Read-only shape of an activity record exposed to application layers.

    Attributes:
        id: Activity row identifier.
        action: Stable activity action key.
        details: Safe contextual details.
        occurred_at: Time the event occurred.
        actor_name: Current display name of the actor, when available.
    """

    id: int
    action: str
    details: Mapping[str, object] | None
    occurred_at: datetime
    actor_name: str | None


@runtime_checkable
class ActivityManager(Protocol):
    """Record and query durable user activity.

    Implementations store timeline entries independently of the event outbox's
    delivery-retention period.
    """

    async def record(
        self,
        *,
        event_id: UUID,
        user_id: int,
        actor_user_id: int | None,
        action: str,
        details: Mapping[str, object] | None,
        occurred_at: datetime,
    ) -> None:
        """Persist an event once, even if outbox delivery is retried.

        Args:
            event_id: Stable identifier of the domain event.
            user_id: User whose timeline receives the entry.
            actor_user_id: User who initiated the operation, if known.
            action: Stable activity key.
            details: Safe, non-secret event details.
            occurred_at: Original event timestamp.
        """
        ...

    async def list_for_user(
        self,
        user_id: int,
        page: Page | None = None,
    ) -> Sequence[ActivityEntry]:
        """Return a user's newest activity first.

        Args:
            user_id: User whose timeline is requested.
            page: Optional result window.

        Returns:
            Activity records ordered newest first.
        """
        ...

    async def count_for_user(self, user_id: int) -> int:
        """Return the total number of recorded activities.

        Args:
            user_id: User whose timeline is counted.

        Returns:
            Number of activity records.
        """
        ...
