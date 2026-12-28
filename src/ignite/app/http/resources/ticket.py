"""Customer- and agent-safe support ticket resource.

The resource exposes only fields safe for this audience.
"""

from datetime import datetime

from pydantic import AliasChoices, BaseModel, ConfigDict, Field

from ignite.app.http.resources.user_reference import UserReferenceResource


class TicketResource(BaseModel):
    """Serialized ticket metadata; conversation entries use a separate route.

    The resource exposes only fields safe for this audience.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    number: int = Field(validation_alias=AliasChoices("number", "id"))
    requester: UserReferenceResource = Field(validation_alias="requester")
    assigned_to: UserReferenceResource | None = None
    title: str
    category: str | None
    team: str | None
    source: str
    status: str
    priority: str
    resolved_at: datetime | None
    closed_at: datetime | None
    created_at: datetime
    updated_at: datetime
