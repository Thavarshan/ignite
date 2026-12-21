"""Reply resource.

This module implements the reply resource.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from ignite.app.http.resources.user_reference import UserReferenceResource


class ReplyResource(BaseModel):
    """Serialised representation of a reply.

    Attributes:
        id: Id.
        thread_id: Identifier of the thread.
        body: Body text of the reply.
        author: Name and identifier of the user who posted the reply.
        created_at: Created at.
        updated_at: Updated at.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    thread_id: int
    body: str
    author: UserReferenceResource = Field(validation_alias="user")
    created_at: datetime
    updated_at: datetime
