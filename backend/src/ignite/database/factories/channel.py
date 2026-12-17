"""Channel factory.

This module implements the channel factory.
"""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from ignite.app.models.channel import Channel
from ignite.database.factories.factory import Factory


class ChannelFactory(Factory[Channel]):
    """Build channel model instances.

    Used by factories and tests to create channels with realistic values.
    """

    model = Channel

    def definition(self) -> dict[str, Any]:
        """Return default attributes for a channel.

        Returns:
            Default attributes for a channel.
        """
        return {
            "name": self.faker.catch_phrase(),
            "slug": f"{self.faker.slug()}-{uuid4().hex[:8]}",
            "description": self.faker.sentence(),
        }
