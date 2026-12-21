"""Permission authorization policy.

This module implements the permission authorization policy.
"""

from ignite.app.enums.resource import Resource
from ignite.app.policies.shared_record import SharedRecordPolicy


class PermissionPolicy(SharedRecordPolicy):
    """Determine which permissions an authenticated user may access.

    Permissions are shared reference data rather than records owned
    by one user, so any user holding the matching
    ``permissions:<action>`` permission may manage them. Granting
    permissions to a role is authorized through ``RolePolicy``, and
    a user's effective permissions are restricted to their own
    record by ``UserPolicy``.
    """

    resource = Resource.PERMISSIONS
