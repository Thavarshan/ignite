"""Single permission resource.

This module implements the single permission resource.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from ignite.app.enums.resource import Resource


class PermissionResource(BaseModel):
    """Serialised representation of a permission.

    Attributes:
        id: Id.
        name: Full permission name, such as ``users:read``.
        resource: Resource the permission targets.
        action: Action granted, such as ``read``.
        description: Description of the permission.
        created_at: Created at.
        updated_at: Updated at.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    resource: Resource
    action: str
    description: str | None = None
    created_at: datetime
    updated_at: datetime
