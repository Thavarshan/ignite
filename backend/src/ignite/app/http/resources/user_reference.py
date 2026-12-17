"""User reference resource.

This module implements the compact user reference embedded in other resources.
"""

from pydantic import BaseModel, ConfigDict


class UserReferenceResource(BaseModel):
    """Compact reference to a user, identified by name.

    Attributes:
        id: Identifier of the user.
        name: Display name of the user.
        username: Unique, generated username.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    username: str
