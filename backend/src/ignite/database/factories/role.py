"""Role factory.

This module implements the role factory.
"""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from ignite.app.models.role import Role
from ignite.database.factories.factory import Factory


class RoleFactory(Factory[Role]):
    """Build role model instances.

    Used by factories and tests to create roles with unique slugs.
    """

    model = Role

    def definition(self) -> dict[str, Any]:
        """Return default attributes for a role.

        Returns:
            Default attributes for a role.
        """
        return {
            "name": self.faker.catch_phrase(),
            "slug": f"{self.faker.slug()}-{uuid4().hex[:8]}",
            "description": self.faker.sentence(),
        }
