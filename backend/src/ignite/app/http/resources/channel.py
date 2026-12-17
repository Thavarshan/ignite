"""Single channel resource.

This module implements the single channel resource.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ChannelResource(BaseModel):
    """Serialised representation of a channel.

    Attributes:
        id: Id.
        name: Name of the record.
        slug: Unique slug identifying the channel.
        description: Description of the channel.
        user_id: Identifier of the user who created the channel.
        created_at: Created at.
        updated_at: Updated at.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: str | None = None
    user_id: int
    created_at: datetime
    updated_at: datetime
