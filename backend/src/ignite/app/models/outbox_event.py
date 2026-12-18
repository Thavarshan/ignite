"""Outbox event model.

This module implements the outbox event model.
"""

from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import DateTime, Index, Integer, String, Uuid, func, text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from ignite.database import Base


class OutboxEventRecord(Base):
    """A domain event stored in the transaction that raised it.

    The row is written with the change that caused the event, so the event
    cannot be lost between the commit and its delivery. Rows that were not
    delivered are delivered later by the relay.

    Attributes:
        id: Identifier of the stored event.
        name: Class name of the event.
        payload: Event fields as JSON.
        created_at: When the event was stored.
        delivered_at: When the listeners ran, or ``None`` while pending.
        attempts: Number of times the relay has tried to deliver the event.
    """

    __tablename__ = "outbox_events"
    __table_args__ = (
        Index(
            "ix_outbox_events_pending",
            "created_at",
            postgresql_where=text("delivered_at IS NULL"),
        ),
        Index("ix_outbox_events_delivered_at", "delivered_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(255))
    payload: Mapped[dict[str, Any]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    delivered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        default=None,
    )
    attempts: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default="0",
    )
