"""SQLAlchemy workflow run repository.

This module implements the sQLAlchemy workflow run repository.
"""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError

from ignite.app.contracts.workflow_run_repository import (
    WorkflowRunRepository,
)
from ignite.app.enums.workflow_run_status import WorkflowRunStatus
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
        scope: str = "prompt",
    ) -> WorkflowRunRecord | None:
        """Return the run that ``user_id`` stored under ``key``, or ``None``.

        Args:
            user_id: Identifier of the user who owns the run.
            key: Idempotency key supplied with the request.
            scope: Operation and resource context for the key.

        Returns:
            The run stored under ``key``, or ``None``.
        """
        result = await self.session.scalars(
            select(WorkflowRunRecord)
            .where(
                WorkflowRunRecord.user_id == user_id,
                WorkflowRunRecord.idempotency_scope == scope,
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
                instance.idempotency_scope or "prompt",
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

    async def for_ticket(
        self,
        ticket_id: int,
    ) -> Sequence[WorkflowRunRecord]:
        """Return runs associated with ``ticket_id``, newest first.

        Args:
            ticket_id: Support ticket identifier.

        Returns:
            Runs associated with the ticket.
        """
        result = await self.session.scalars(
            select(WorkflowRunRecord)
            .where(WorkflowRunRecord.ticket_id == ticket_id)
            .order_by(
                WorkflowRunRecord.created_at.desc(),
                WorkflowRunRecord.id.desc(),
            ),
        )
        return list(result.all())

    async def claim(
        self,
        run_id: UUID,
        *,
        execution_id: UUID,
        started_at: datetime,
    ) -> WorkflowRunRecord | None:
        """Atomically claim a queued or retryable failed run.

        Args:
            run_id: Workflow run identifier.
            execution_id: Identifier assigned to this graph attempt.
            started_at: Time the attempt starts.

        Returns:
            The claimed run, or ``None`` if its state changed.
        """
        async with self.transaction():
            result = await self.session.execute(
                update(WorkflowRunRecord)
                .where(
                    WorkflowRunRecord.id == run_id,
                    WorkflowRunRecord.status.in_(
                        [
                            WorkflowRunStatus.QUEUED,
                            WorkflowRunStatus.FAILED,
                        ],
                    ),
                )
                .values(
                    status=WorkflowRunStatus.RUNNING,
                    started_at=started_at,
                    finished_at=None,
                    error=None,
                    error_code=None,
                    execution_id=execution_id,
                    attempt_count=WorkflowRunRecord.attempt_count + 1,
                    updated_at=started_at,
                )
                .returning(WorkflowRunRecord.id),
            )
            if result.scalar_one_or_none() is None:
                return None
            record = await self.session.scalars(
                select(WorkflowRunRecord)
                .where(WorkflowRunRecord.id == run_id)
                .execution_options(populate_existing=True),
            )
            return record.one_or_none()

    async def cancel_queued(
        self,
        run_id: UUID,
        *,
        user_id: int,
        cancelled_at: datetime,
    ) -> WorkflowRunRecord | None:
        """Atomically cancel a queued run before a worker claims it.

        Args:
            run_id: Workflow run identifier.
            user_id: Owner of the run.
            cancelled_at: Time the run was cancelled.

        Returns:
            The cancelled run, or ``None`` if it was not queued.
        """
        async with self.transaction():
            result = await self.session.execute(
                update(WorkflowRunRecord)
                .where(
                    WorkflowRunRecord.id == run_id,
                    WorkflowRunRecord.user_id == user_id,
                    WorkflowRunRecord.status == WorkflowRunStatus.QUEUED,
                )
                .values(
                    status=WorkflowRunStatus.CANCELLED,
                    cancelled_at=cancelled_at,
                    finished_at=cancelled_at,
                    updated_at=cancelled_at,
                )
                .returning(WorkflowRunRecord.id),
            )
            if result.scalar_one_or_none() is None:
                return None
            record = await self.session.scalars(
                select(WorkflowRunRecord)
                .where(WorkflowRunRecord.id == run_id)
                .execution_options(populate_existing=True),
            )
            return record.one_or_none()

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
