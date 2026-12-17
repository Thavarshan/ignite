"""User seeder.

This module implements the user seeder.
"""

from ignite.database.factories.user import (
    UserFactory,
)
from ignite.database.seeders.seeder import Seeder


class UserSeeder(Seeder):
    """Seed the users table.

    Attributes:
        users: User factory.
    """

    def __init__(self, users: UserFactory) -> None:
        """Store the user factory.

        Args:
            users: User factory.
        """
        self.users = users

    async def run(self) -> None:
        """Create a batch of users.

        The batch of users is created.
        """
        await self.users.create_many(10)
