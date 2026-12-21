"""Permission options resource.

This module implements the permission options resource.
"""

from pydantic import BaseModel


class PermissionOptionsResource(BaseModel):
    """The resources and actions a permission name can be built from.

    Attributes:
        resources: Resources a permission can target.
        actions: Actions a permission can grant.
    """

    resources: list[str]
    actions: list[str]
