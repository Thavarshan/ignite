"""Workflow run authorization policy.

This module implements the workflow run authorization policy.
"""

from ignite.app.models.user import User
from ignite.app.models.workflow_run import WorkflowRunRecord
from ignite.app.policies.access import is_admin


class WorkflowRunPolicy:
    """Authorize access to workflow runs for authenticated users.

    Users may view the runs they started. Administrators may view every run.
    """

    def view(self, user: User, record: WorkflowRunRecord) -> bool:
        """Allow viewing one's own runs, or any run as an administrator.

        Args:
            user: User record.
            record: Record to persist or inspect.

        Returns:
            Whether the condition holds.
        """
        return is_admin(user) or user.id == record.user_id
