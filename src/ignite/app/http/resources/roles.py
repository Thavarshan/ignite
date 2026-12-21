"""Role collection resource.

This module implements the role collection resource.
"""

from pydantic import BaseModel

from ignite.app.http.resources.role import RoleResource


class RolesResource(BaseModel):
    """Serialised collection of roles.

    Attributes:
        data: Role records.
    """

    data: list[RoleResource]
