"""Thread resource.

This module implements the thread resource.
"""

from datetime import datetime

from pydantic import AliasPath, BaseModel, ConfigDict, Field

from ignite.app.http.resources.user_reference import UserReferenceResource


class ThreadResource(BaseModel):
    """Serialised representation of a thread.

    Attributes:
        id: Id.
        channel_id: Identifier of the channel.
        channel_slug: Slug of the channel the thread belongs to.
        title: Title of the thread.
        slug: Unique slug identifying the thread.
        body: Body text of the opening post.
        author: Name and identifier of the user who opened the thread.
        assigned_to: Name and identifier of the assigned agent, if any.
        created_at: Created at.
        updated_at: Updated at.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    channel_id: int
    channel_slug: str = Field(validation_alias=AliasPath("channel", "slug"))
    title: str
    slug: str
    body: str
    author: UserReferenceResource = Field(validation_alias="user")
    assigned_to: UserReferenceResource | None = None
    created_at: datetime
    updated_at: datetime
