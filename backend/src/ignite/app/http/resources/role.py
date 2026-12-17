"""Single role resource.

This module implements the single role resource.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class RoleResource(BaseModel):
    """Serialised representation of a role.

    Attributes:
        id: Id.
        name: Name of the record.
        slug: Unique slug identifying the role.
        description: Description of the role.
        created_at: Created at.
        updated_at: Updated at.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: str | None = None
    created_at: datetime
    updated_at: datetime
