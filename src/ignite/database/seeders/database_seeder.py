"""Compose the safe, local demo database seeders.

This module implements the default database seeding workflow.
"""

from ignite.app.support.repository import Config
from ignite.database.seeders.seeder import Seeder


class DatabaseSeeder(Seeder):
    """Seed RBAC and the complete local demo dataset.

    Attributes:
        config: Application configuration.
        rbac: Built-in roles, permissions, and administrator seeder.
        demo_data: Accounts, forum, activity, and AI history seeder.
    """

    def __init__(
        self,
        config: Config,
        rbac: Seeder,
        demo_data: Seeder,
    ) -> None:
        """Store configuration and the component seeders.

        Args:
            config: Application configuration.
            rbac: Built-in RBAC seeder.
            demo_data: Local demo dataset seeder.
        """
        self.config = config
        self.rbac = rbac
        self.demo_data = demo_data

    async def run(self) -> None:
        """Seed the complete dataset, only in a local environment.

        RBAC is created first so demo users can be assigned the built-in
        roles. Refuse to create accounts with a shared demo password outside
        local development.
        """
        if self.config.require_str("app.env") != "local":
            message = (
                "Demo database seeding is available only with APP_ENV=local."
            )
            raise RuntimeError(message)
        await self.rbac.run()
        await self.demo_data.run()
