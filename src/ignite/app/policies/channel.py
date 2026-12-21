"""Channel authorization policy.

This module implements the channel authorization policy.
"""

from ignite.app.enums.resource import Resource
from ignite.app.models.user import User
from ignite.app.policies.access import is_admin
from ignite.app.policies.shared_record import SharedRecordPolicy


class ChannelPolicy(SharedRecordPolicy):
    """Determine which channels an authenticated user may access.

    Channels are administered centrally: only administrators may
    create, update, or delete them, while any user holding the
    ``channels:read`` permission may read them.
    """

    resource = Resource.CHANNELS

    def create(self, user: User) -> bool:
        """Allow creating a channel only for administrators.

        Args:
            user: User record.

        Returns:
            Whether the condition holds.
        """
        return is_admin(user)

    def update(self, user: User, _record: object) -> bool:
        """Allow updating a channel only for administrators.

        Args:
            user: User record.
            _record: Record to inspect.

        Returns:
            Whether the condition holds.
        """
        return is_admin(user)

    def delete(self, user: User, _record: object) -> bool:
        """Allow deleting a channel only for administrators.

        Args:
            user: User record.
            _record: Record to inspect.

        Returns:
            Whether the condition holds.
        """
        return is_admin(user)
