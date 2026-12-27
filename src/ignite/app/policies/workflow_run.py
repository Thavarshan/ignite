"""Workflow run authorization policy.

This module implements the workflow run authorization policy.
"""

from ignite.app.enums.permission_action import PermissionAction
from ignite.app.enums.resource import Resource
from ignite.app.models.user import User
from ignite.app.models.workflow_run import WorkflowRunRecord
from ignite.app.policies.access import allows_owned_action
from ignite.app.policies.ownership import OwnedRecordPolicy


class WorkflowRunPolicy(OwnedRecordPolicy):
    """Authorize access to workflow runs for authenticated users.

    Users may view the runs they started. Administrators may view every run.
    """

    resource = Resource.WORKFLOWS

    def view(self, user: User, record: object) -> bool:
        """Allow viewing an owned run when the user has read permission.

        Args:
            user: User record.
            record: Record to persist or inspect.

        Returns:
            Whether the condition holds.
        """
        if not isinstance(record, WorkflowRunRecord):
            return False
        return allows_owned_action(
            user,
            self.resource,
            PermissionAction.READ,
            record.user_id,
        )
