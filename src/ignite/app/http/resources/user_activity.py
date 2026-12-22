"""User activity timeline resources.

Defines the activity entry and paginated response sent to the frontend.
"""

from __future__ import annotations

from datetime import datetime  # noqa: TC003 — Pydantic resolves model fields.
from typing import Any

from pydantic import BaseModel, ConfigDict


class UserActivityResource(BaseModel):
    """One safe-to-display timeline event.

    Attributes:
        id: Activity record identifier.
        action: Stable activity action key.
        details: Safe contextual details.
        occurred_at: Time the event occurred.
        actor_name: Current display name of the actor, when available.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    action: str
    details: dict[str, Any] | None
    occurred_at: datetime
    actor_name: str | None


class UserActivityPageResource(BaseModel):
    """One page of user activity and the total count.

    Attributes:
        data: Activity entries on this page.
        total: Total entries in the user's timeline.
    """

    data: list[UserActivityResource]
    total: int
