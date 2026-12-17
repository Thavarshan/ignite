"""Database seeder.

This module implements the database seeder.
"""

from ignite.database.seeders.forums import (
    ForumSeeder,
)
from ignite.database.seeders.seeder import Seeder
from ignite.database.seeders.users import (
    UserSeeder,
)


class DatabaseSeeder(Seeder):
    """Run the application's default seeders.

    Attributes:
        users: User seeder.
        forums: Forum seeder.
    """

    def __init__(self, users: UserSeeder, forums: ForumSeeder) -> None:
        """Store the seeders to run.

        Args:
            users: User seeder.
            forums: Forum seeder.
        """
        self.users = users
        self.forums = forums

    async def run(self) -> None:
        """Run every default seeder.

        Every default seeder runs in declaration order.
        """
        await self.users.run()
        await self.forums.run()
