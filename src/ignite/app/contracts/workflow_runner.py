"""Workflow runner contract.

This module implements the workflow runner contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from uuid import UUID


@runtime_checkable
class WorkflowRunner(Protocol):
    """Run AI workflows and persist their outcomes.

    Implementations of this protocol provide these operations.
    """

    async def run(
        self,
        *,
        run_id: UUID,
        user_id: int | None = None,
    ) -> str:
        """Run the saved workflow for its owner and return its response.

        Args:
            run_id: Identifier of the workflow run.
            user_id: Expected owner from the queued job, when supplied.

        Returns:
            The response stored on the workflow run.
        """
        ...
