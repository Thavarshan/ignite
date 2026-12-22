"""Compose the local demo and load-test database seeders.

This module implements the default database seeding workflow.
"""

from ignite.app.support.repository import Config
from ignite.database.seeders.seeder import Seeder


class DatabaseSeeder(Seeder):
    """Seed RBAC, the local demo dataset, and load-test records.

    Attributes:
        config: Application configuration.
        rbac: Built-in roles, permissions, and administrator seeder.
        demo_data: Accounts, forum, activity, and AI history seeder.
        load_test: Large local load-test fixture seeder.
    """

    def __init__(
        self,
        config: Config,
        rbac: Seeder,
        demo_data: Seeder,
        load_test: Seeder,
    ) -> None:
        """Store configuration and the component seeders.

        Args:
            config: Application configuration.
            rbac: Built-in RBAC seeder.
            demo_data: Local demo dataset seeder.
            load_test: Local load-test dataset seeder.
        """
        self.config = config
        self.rbac = rbac
        self.demo_data = demo_data
        self.load_test = load_test

    async def run(self) -> None:
        """Seed the complete local dataset, only in a local environment.

        RBAC is created first so demo users can be assigned the built-in
        roles. The demo dataset is followed by the large load-test fixtures.
        Refuse to create shared-password accounts outside local development.
        """
        if self.config.require_str("app.env") != "local":
            message = (
                "Demo database seeding is available only with APP_ENV=local."
            )
            raise RuntimeError(message)
        await self.rbac.run()
        await self.demo_data.run()
        await self.load_test.run()
