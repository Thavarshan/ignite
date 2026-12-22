"""SQLAlchemy repository for user activity.

Implements durable writes, idempotency, and paginated timeline reads.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from ignite.app.contracts.activity_manager import ActivityManager
from ignite.app.models.user_activity import UserActivityRecord
from ignite.app.repositories.pagination import paginate
from ignite.app.repositories.repository import Repository

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence
    from datetime import datetime
    from uuid import UUID

    from ignite.app.contracts.activity_manager import ActivityEntry
    from ignite.app.pagination.page import Page


class SqlUserActivityRepository(
    Repository[UserActivityRecord],
    ActivityManager,
):
    """Persist activity entries and list them by user.

    Attributes:
        session: Request-scoped database session.
    """

    model = UserActivityRecord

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
        """Insert an activity unless this event was already consumed.

        Args:
            event_id: Stable identifier of the source event.
            user_id: User whose timeline receives the activity.
            actor_user_id: User initiating the event, when known.
            action: Stable activity action key.
            details: Safe contextual values.
            occurred_at: Timestamp of the source event.
        """
        try:
            async with self.session.begin_nested():
                self.session.add(
                    UserActivityRecord(
                        event_id=event_id,
                        user_id=user_id,
                        actor_user_id=actor_user_id,
                        action=action,
                        details=dict(details) if details is not None else None,
                        occurred_at=occurred_at,
                    ),
                )
                await self.session.flush()
        except IntegrityError:
            existing = await self.session.scalar(
                select(UserActivityRecord.id).where(
                    UserActivityRecord.event_id == event_id,
                ),
            )
            if existing is None:
                raise

    async def list_for_user(
        self,
        user_id: int,
        page: Page | None = None,
    ) -> Sequence[ActivityEntry]:
        """Return newest activity for a user, with stable tie ordering.

        Args:
            user_id: User whose activity is requested.
            page: Optional result window.

        Returns:
            The user's activity rows, newest first.
        """
        statement = (
            select(UserActivityRecord)
            .where(UserActivityRecord.user_id == user_id)
            .order_by(
                UserActivityRecord.occurred_at.desc(),
                UserActivityRecord.id.desc(),
            )
        )
        result = await self.session.scalars(paginate(statement, page))
        return result.all()

    async def count_for_user(self, user_id: int) -> int:
        """Count activity rows belonging to a user.

        Args:
            user_id: User whose activity is counted.

        Returns:
            Number of matching rows.
        """
        result = await self.session.scalar(
            select(func.count())
            .select_from(UserActivityRecord)
            .where(UserActivityRecord.user_id == user_id),
        )
        return int(result or 0)
