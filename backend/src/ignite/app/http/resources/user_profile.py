"""Public user profile resource.

This module implements the public user profile resource.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class UserProfileResource(BaseModel):
    """Serialised public profile of a user, without contact details.

    Attributes:
        name: Name of the record.
        username: Unique, generated username.
        created_at: Created at.
    """

    model_config = ConfigDict(from_attributes=True)

    name: str
    username: str
    created_at: datetime
