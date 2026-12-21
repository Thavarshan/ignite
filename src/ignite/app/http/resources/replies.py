"""Reply collection resource.

This module implements the reply collection resource.
"""

from pydantic import BaseModel

from ignite.app.http.resources.reply import ReplyResource


class RepliesResource(BaseModel):
    """Serialised collection of replies.

    Attributes:
        data: Reply records.
    """

    data: list[ReplyResource]
