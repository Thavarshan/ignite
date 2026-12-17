"""Thread factory.

This module implements the thread factory.
"""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from ignite.app.models.thread import Thread
from ignite.database.factories.factory import Factory


class ThreadFactory(Factory[Thread]):
    """Build thread model instances.

    Used by factories and tests to create threads on existing channels.
    """

    model = Thread

    def definition(self) -> dict[str, Any]:
        """Return default attributes for a thread.

        Returns:
            Default attributes for a thread.
        """
        return {
            "title": self.faker.sentence(nb_words=6),
            "slug": f"{self.faker.slug()}-{uuid4().hex[:8]}",
            "body": self.faker.paragraph(nb_sentences=3),
        }
