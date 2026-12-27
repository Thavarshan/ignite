"""SQLAlchemy workflow run repository.

This module implements the sQLAlchemy workflow run repository.
"""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from ignite.app.contracts.workflow_run_repository import (
    WorkflowRunRepository,
)
from ignite.app.models.workflow_run import WorkflowRunRecord
from ignite.app.pagination.page import Page
from ignite.app.repositories.pagination import paginate
from ignite.app.repositories.repository import Repository


class SqlWorkflowRunRepository(
    Repository[WorkflowRunRecord],
    WorkflowRunRepository,
):
    """SQLAlchemy persistence operations for workflow runs.

    Implements the workflow run repository contract on the request-scoped
    session.
    """

    model = WorkflowRunRecord

    async def for_user(
        self,
        user_id: int,
        page: Page | None = None,
    ) -> Sequence[WorkflowRunRecord]:
        """Return the runs that ``user_id`` started, newest first.

        Args:
            user_id: Identifier of the user who owns the runs.
            page: Window to return, or ``None`` for every run.

        Returns:
            The runs started by ``user_id``, newest first.
        """
        result = await self.session.scalars(
            paginate(
                select(WorkflowRunRecord)
                .where(WorkflowRunRecord.user_id == user_id)
                .order_by(
                    WorkflowRunRecord.created_at.desc(),
                    WorkflowRunRecord.id.desc(),
                ),
                page,
            ),
        )
        return list(result.all())

    async def find_by_idempotency_key(
        self,
        user_id: int,
        key: str,
    ) -> WorkflowRunRecord | None:
        """Return the run that ``user_id`` stored under ``key``, or ``None``.

        Args:
            user_id: Identifier of the user who owns the run.
            key: Idempotency key supplied with the request.

        Returns:
            The run stored under ``key``, or ``None``.
        """
        result = await self.session.scalars(
            select(WorkflowRunRecord)
            .where(
                WorkflowRunRecord.user_id == user_id,
                WorkflowRunRecord.idempotency_key == key,
            )
            .limit(1),
        )
        return result.first()

    async def add_or_find(
        self,
        instance: WorkflowRunRecord,
    ) -> tuple[WorkflowRunRecord, bool]:
        """Persist ``instance``, or return the run already stored under its key.

        The unique constraint on ``(user_id, idempotency_key)`` decides which
        of two concurrent requests wins. The other receives the winning run.

        Args:
            instance: Model instance to persist.

        Returns:
            The persisted run, and whether this call created it.

        Raises:
            IntegrityError: When the conflict is not an idempotency key match.
        """
        try:
            return await self.add(instance), True
        except IntegrityError:
            if instance.idempotency_key is None:
                raise
            existing = await self.find_by_idempotency_key(
                instance.user_id,
                instance.idempotency_key,
            )
            if existing is None:
                raise
            return existing, False

    async def tokens_since(self, user_id: int, since: datetime) -> int:
        """Return the tokens ``user_id``'s runs used since ``since``.

        Args:
            user_id: Identifier of the user who owns the runs.
            since: Only runs created at or after this moment are counted.

        Returns:
            The input and output tokens recorded on those runs. Runs that
            recorded no usage count as zero.
        """
        result = await self.session.scalar(
            select(
                func.coalesce(
                    func.sum(
                        func.coalesce(WorkflowRunRecord.input_tokens, 0)
                        + func.coalesce(WorkflowRunRecord.output_tokens, 0),
                    ),
                    0,
                ),
            ).where(
                WorkflowRunRecord.user_id == user_id,
                WorkflowRunRecord.created_at >= since,
            ),
        )
        return int(result or 0)

    async def prune_older_than(self, retention_days: int) -> int:
        """Delete workflow data beyond its configured retention age.

        Args:
            retention_days: Age after which records are removed.

        Returns:
            Number of deleted records.
        """
        cutoff = datetime.now(UTC) - timedelta(days=retention_days)
        result = await self.session.execute(
            delete(WorkflowRunRecord).where(
                WorkflowRunRecord.created_at < cutoff,
            ),
        )
        return int(getattr(result, "rowcount", 0) or 0)
