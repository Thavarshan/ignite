"""Role enum.

This module implements the predefined role slugs. The values
match the slugs of the roles seeded by ``ignite rbac:seed``.
"""

from enum import StrEnum


class Role(StrEnum):
    """A predefined role that can be assigned to users.

    Registration accepts only these values for its optional
    ``role`` input.
    """

    ADMIN = "admin"
    AGENT = "agent"
    USER = "user"

    @classmethod
    def has(cls, slug: str) -> bool:
        """Return whether ``slug`` names a built-in role.

        Args:
            slug: Role slug to check.

        Returns:
            Whether ``slug`` names a built-in role.
        """
        return any(member.value == slug for member in cls)
