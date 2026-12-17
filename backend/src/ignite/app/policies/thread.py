"""Thread authorization policy.

This module implements the thread authorization policy.
"""

from ignite.app.enums.resource import Resource
from ignite.app.policies.ownership import OwnedRecordPolicy


class ThreadPolicy(OwnedRecordPolicy):
    """Authorize access to threads for authenticated users.

    Access is granted only when the permission and ownership
    checks pass.
    """

    resource = Resource.THREADS
