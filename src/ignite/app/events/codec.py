"""Event codec.

This module implements storing events as JSON and restoring them.
"""

from __future__ import annotations

import json
from dataclasses import fields
from datetime import datetime
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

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
        if isinstance(value, (datetime, UUID)):
            values[item.name] = (
                str(value) if isinstance(value, UUID) else value.isoformat()
            )
        else:
            values[item.name] = value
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
    event_id = values.get("event_id")
    if isinstance(event_id, str):
        values["event_id"] = UUID(event_id)
    elif not isinstance(event_id, UUID):
        legacy_payload = json.dumps(
            {"name": name, "payload": payload},
            sort_keys=True,
            separators=(",", ":"),
        )
        values["event_id"] = uuid5(NAMESPACE_URL, legacy_payload)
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
