"""Forum seeder.

This module implements the forum seeder.
"""

from ignite.database.factories.channel import (
    ChannelFactory,
)
from ignite.database.factories.reply import (
    ReplyFactory,
)
from ignite.database.factories.thread import (
    ThreadFactory,
)
from ignite.database.factories.user import (
    UserFactory,
)
from ignite.database.seeders.seeder import Seeder


class ForumSeeder(Seeder):
    """Seed a channel with a thread and its replies.

    Attributes:
        users: User factory.
        channels: Channel factory.
        threads: Thread factory.
        replies: Reply factory.
    """

    def __init__(
        self,
        users: UserFactory,
        channels: ChannelFactory,
        threads: ThreadFactory,
        replies: ReplyFactory,
    ) -> None:
        """Store the model factories.

        Args:
            users: User factory.
            channels: Channel factory.
            threads: Thread factory.
            replies: Reply factory.
        """
        self.users = users
        self.channels = channels
        self.threads = threads
        self.replies = replies

    async def run(self) -> None:
        """Create a user, a channel, a thread and its replies.

        The user, channel, thread and replies are created.
        """
        user = await self.users.create()
        channel = await self.channels.create(user_id=user.id)
        thread = await self.threads.create(
            channel_id=channel.id,
            user_id=user.id,
        )
        await self.replies.create_many(
            3,
            thread_id=thread.id,
            user_id=user.id,
        )
