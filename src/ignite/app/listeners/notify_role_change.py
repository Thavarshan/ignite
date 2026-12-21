"""Role change notification listener.

This module implements the listener that tells a user when an elevated role
is granted or removed.
"""

from ignite.app.contracts.job_dispatcher import (
    JobDispatcher,
)
from ignite.app.contracts.listener import EventListener
from ignite.app.contracts.notifier import (
    Notifier,
)
from ignite.app.contracts.role_repository import (
    RoleRepository,
)
from ignite.app.contracts.user_repository import (
    UserRepository,
)
from ignite.app.enums.role import Role as RoleName
from ignite.app.events.event import Event
from ignite.app.events.role_assigned import RoleAssigned
from ignite.app.events.role_unassigned import RoleUnassigned
from ignite.app.jobs.send_role_changed_email import SendRoleChangedEmailJob
from ignite.app.notifications.notification import Notification

ELEVATED_ROLES = frozenset({RoleName.ADMIN.value, RoleName.AGENT.value})


class NotifyRoleChange(EventListener):
    """Notify a user when an elevated role is granted or removed.

    Default roles are skipped, because registration assigns the default role
    through the same events.

    Attributes:
        jobs: Jobs to dispatch.
        notifier: Notifier delivering in-app notifications.
        roles: Role repository.
        users: User repository.
    """

    def __init__(
        self,
        jobs: JobDispatcher,
        notifier: Notifier,
        roles: RoleRepository,
        users: UserRepository,
    ) -> None:
        """Store the job dispatcher, notifier and repositories.

        Args:
            jobs: Jobs to dispatch.
            notifier: Notifier delivering in-app notifications.
            roles: Role repository.
            users: User repository.
        """
        self.jobs = jobs
        self.notifier = notifier
        self.roles = roles
        self.users = users

    async def handle(self, event: Event) -> None:
        """Notify the user whose elevated role changed.

        Args:
            event: Event being handled.
        """
        if not isinstance(event, (RoleAssigned, RoleUnassigned)):
            return
        role = await self.roles.find(event.role_id)
        if role is None or role.slug not in ELEVATED_ROLES:
            return
        user = await self.users.find(event.user_id)
        if user is None:
            return
        assigned = isinstance(event, RoleAssigned)
        action = "granted to" if assigned else "removed from"
        await self.notifier.notify(
            Notification(
                recipient=user.email,
                message=f"The {role.name} role was {action} your account.",
            ),
        )
        await self.jobs.dispatch(
            SendRoleChangedEmailJob(
                email=user.email,
                role_name=role.name,
                assigned=assigned,
            ),
        )
