"""Role authorization policy.

This module implements the role authorization policy.
"""

from ignite.app.enums.resource import Resource
from ignite.app.policies.shared_record import SharedRecordPolicy


class RolePolicy(SharedRecordPolicy):
    """Determine which roles an authenticated user may access.

    Roles are shared reference data rather than records owned by
    one user, so any user holding the matching ``roles:<action>``
    permission may manage them. Assignment to a user is still
    granted by ``UserPolicy.manage_roles`` under ``roles:update``.
    """

    resource = Resource.ROLES
