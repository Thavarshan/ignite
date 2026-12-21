"""Permission collection resource.

This module implements the permission collection resource.
"""

from pydantic import BaseModel

from ignite.app.http.resources.permission import PermissionResource


class PermissionsResource(BaseModel):
    """Serialised collection of permissions.

    Attributes:
        data: Permission records.
    """

    data: list[PermissionResource]
