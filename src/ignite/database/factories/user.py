"""User factory.

This module implements the user factory.
"""

from typing import Any
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from ignite.app.contracts.hasher import Hasher
from ignite.app.models.user import User
from ignite.app.support.slug import slugify
from ignite.database.factories.factory import Factory


class UserFactory(Factory[User]):
    """Build user model instances.

    Attributes:
        session: Database session.
        hasher: Password hasher.
    """

    model = User

    def __init__(self, session: AsyncSession, hasher: Hasher) -> None:
        """Store the session, hasher and faker generator.

        Args:
            session: Database session.
            hasher: Password hasher.
        """
        super().__init__(session)
        self.hasher = hasher

    def definition(self) -> dict[str, Any]:
        """Return default attributes for a user.

        Returns:
            Default attributes for a user.
        """
        name = self.faker.name()
        return {
            "name": name,
            "username": f"{slugify(name)}-{uuid4().hex[:8]}",
            "email": f"{uuid4().hex}@example.com",
            "password": self.hasher.hash("password123"),
        }
