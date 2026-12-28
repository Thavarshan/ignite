"""Ticket conversation message resource.

The resource exposes only fields safe for this audience.
"""

from datetime import datetime

from pydantic import AliasPath, BaseModel, ConfigDict, Field

from ignite.app.http.resources.user_reference import UserReferenceResource


class TicketMessageResource(BaseModel):
    """Serialized public message or staff-visible internal note.

    The resource exposes only fields safe for this audience.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    author: UserReferenceResource | None = Field(
        default=None,
        validation_alias=AliasPath("author"),
    )
    body: str
    is_internal: bool
    created_at: datetime
