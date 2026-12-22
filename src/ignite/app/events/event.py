"""Base domain event.

This module implements the base domain event.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID, uuid4


@dataclass(frozen=True, kw_only=True)
class Event:
    """Base class for every domain event.

    Attributes:
        event_id: Stable identifier used by durable event consumers.
        occurred_at: Occurred at.
        actor_user_id: User who initiated the event, when known.
    """

    event_id: UUID = field(default_factory=uuid4)
    occurred_at: datetime = field(
        default_factory=lambda: datetime.now(UTC),
    )
    actor_user_id: int | None = None

    @property
    def event_name(self) -> str:
        """Return the event name used by logs and broadcasts.

        Returns:
            The event name used by logs and broadcasts.
        """
        return type(self).__name__
