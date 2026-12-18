"""Event codec.

This module implements storing events as JSON and restoring them.
"""

from __future__ import annotations

from dataclasses import fields
from datetime import datetime
from typing import Any

from ignite.app.events.event import Event


def serialize(event: Event) -> dict[str, Any]:
    """Return the fields of ``event`` as JSON-compatible values.

    Args:
        event: Event being stored.

    Returns:
        The event fields, with timestamps as ISO 8601 strings.
    """
    values: dict[str, Any] = {}
    for item in fields(event):
        value = getattr(event, item.name)
        values[item.name] = (
            value.isoformat() if isinstance(value, datetime) else value
        )
    return values


def deserialize(name: str, payload: dict[str, Any]) -> Event:
    """Rebuild the event class ``name`` from stored ``payload``.

    Args:
        name: Class name stored with the event.
        payload: Fields produced by :func:`serialize`.

    Returns:
        The restored event.

    Raises:
        LookupError: When no event class has that name.
    """
    event_type = _registry().get(name)
    if event_type is None:
        message = f"Unknown event type: {name}"
        raise LookupError(message)
    values = dict(payload)
    occurred_at = values.get("occurred_at")
    if isinstance(occurred_at, str):
        values["occurred_at"] = datetime.fromisoformat(occurred_at)
    return event_type(**values)


def _registry() -> dict[str, type[Event]]:
    """Return every event class by name.

    Returns:
        A mapping of class name to event class, including subclasses.
    """
    found: dict[str, type[Event]] = {}
    pending: list[type[Event]] = [Event]
    while pending:
        current = pending.pop()
        for subclass in current.__subclasses__():
            found[subclass.__name__] = subclass
            pending.append(subclass)
    return found
