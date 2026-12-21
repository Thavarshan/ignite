"""Reply authorization policy.

This module implements the reply authorization policy.
"""

from ignite.app.enums.resource import Resource
from ignite.app.policies.ownership import OwnedRecordPolicy


class ReplyPolicy(OwnedRecordPolicy):
    """Authorize access to replies for authenticated users.

    Access is granted only when the permission and ownership
    checks pass.
    """

    resource = Resource.REPLIES
