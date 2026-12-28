"""Ticket lifecycle history resource.

The resource exposes only fields safe for this audience.
"""

from datetime import datetime

from pydantic import AliasPath, BaseModel, ConfigDict, Field

from ignite.app.http.resources.user_reference import UserReferenceResource


class TicketStatusHistoryResource(BaseModel):
    """Safe status transition metadata without internal reason text.

    The resource exposes only fields safe for this audience.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    actor: UserReferenceResource | None = Field(
        default=None,
        validation_alias=AliasPath("actor"),
    )
    from_status: str | None
    to_status: str
    created_at: datetime
