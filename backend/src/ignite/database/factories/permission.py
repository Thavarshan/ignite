"""Permission factory.

This module implements the permission factory.
"""

from __future__ import annotations

from typing import Any

from ignite.app.enums.resource import Resource
from ignite.app.models.permission import Permission
from ignite.database.factories.factory import Factory


class PermissionFactory(Factory[Permission]):
    """Build permission model instances.

    Used by factories and tests to create permissions with valid names.
    """

    model = Permission

    def definition(self) -> dict[str, Any]:
        """Return default attributes for a permission.

        Returns:
            Default attributes for a permission.
        """
        resource = Resource(
            self.faker.random_element([item.value for item in Resource]),
        )
        action = self.faker.word()
        return {
            "name": f"{resource.value}:{action}",
            "resource": resource,
            "action": action,
            "description": self.faker.sentence(),
        }
