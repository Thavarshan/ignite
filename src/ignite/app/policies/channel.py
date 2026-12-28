"""Channel authorization policy.

This module binds channel authorization to the shared RBAC policy.
"""

from ignite.app.enums.resource import Resource
from ignite.app.policies.shared_record import SharedRecordPolicy


class ChannelPolicy(SharedRecordPolicy):
    """Authorize channel operations through channel permissions.

    Administrators retain the standard role-based permission bypass.
    """

    resource = Resource.CHANNELS
