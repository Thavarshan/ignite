"""Single user resource.

This module implements the single user resource.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class UserResource(BaseModel):
    """Serialised representation of a user.

    Attributes:
        id: Id.
        name: Name of the record.
        username: Unique, generated username.
        email: Email address.
        created_at: Created at.
        invitation_pending: Whether the owner still has to accept an invitation.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    username: str
    email: str
    created_at: datetime
    invitation_pending: bool = False
