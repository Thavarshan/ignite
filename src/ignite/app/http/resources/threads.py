"""Thread collection resource.

This module implements the thread collection resource.
"""

from pydantic import BaseModel

from ignite.app.http.resources.thread import ThreadResource


class ThreadsResource(BaseModel):
    """Serialised collection of threads.

    Attributes:
        data: Thread records.
    """

    data: list[ThreadResource]
