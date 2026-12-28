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

    def view_any(self, user: User) -> bool:
        """Require read permission to inspect workflow history.

        Args:
            user: Authenticated user.

        Returns:
            Whether the user may read workflow history.
        """
        return super().view_any(user)

    def cancel(self, user: User, record: object) -> bool:
        """Allow creators to cancel their queued runs.

        Administrators may cancel any run; ordinary users need run-creation
        permission and must own the record.
        """
        if not isinstance(record, WorkflowRunRecord):
            return False
        return allows_owned_action(
            user,
            self.resource,
            PermissionAction.CREATE,
            record.user_id,
        )

    def view(
        self,
        user: User,
        record: object,
        *,
        ticket_access: bool = False,
    ) -> bool:
        """Allow viewing an owned run when the user has read permission.

        Args:
            user: User record.
            record: Record to persist or inspect.
            ticket_access: Whether an associated support ticket is visible.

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
        ) or (
            ticket_access
            and allows_owned_action(
                user,
                self.resource,
                PermissionAction.READ,
                user.id,
            )
        )
