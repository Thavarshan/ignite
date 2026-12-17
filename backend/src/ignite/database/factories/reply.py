"""Reply factory.

This module implements the reply factory.
"""

from __future__ import annotations

from typing import Any

from ignite.app.models.reply import Reply
from ignite.database.factories.factory import Factory


class ReplyFactory(Factory[Reply]):
    """Build reply model instances.

    Used by factories and tests to create replies on existing threads.
    """

    model = Reply

    def definition(self) -> dict[str, Any]:
        """Return default attributes for a reply.

        Returns:
            Default attributes for a reply.
        """
        return {
            "body": self.faker.paragraph(nb_sentences=2),
        }
