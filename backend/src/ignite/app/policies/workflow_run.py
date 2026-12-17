"""Workflow run authorization policy.

This module implements the workflow run authorization policy.
"""

from ignite.app.models.user import User
from ignite.app.models.workflow_run import WorkflowRunRecord
from ignite.app.policies.access import is_admin


class WorkflowRunPolicy:
    """Authorize access to workflow runs for authenticated users.

    Access is granted only to the user who started the run.
    """

    def view(self, user: User, record: WorkflowRunRecord) -> bool:
        """Allow viewing only one's own workflow runs.

        Args:
            user: User record.
            record: Record to persist or inspect.

        Returns:
            Whether the condition holds.
        """
        return is_admin(user) or user.id == record.user_id
