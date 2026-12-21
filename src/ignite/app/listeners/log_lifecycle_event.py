"""Lifecycle event logger base listener.

This module implements the base listener that logs a fixed set of
domain events with their identifying fields.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

import structlog

from ignite.app.contracts.listener import EventListener

if TYPE_CHECKING:
    from ignite.app.events.event import Event

logger = structlog.get_logger(__name__)


class LogLifecycleEvent(EventListener):
    """Log the configured lifecycle events to the application log.

    Subclasses declare the ``log_name`` written for each event, the
    ``events`` they log, and the ``identifier`` field naming the
    record the event refers to.

    Attributes:
        log_name: Name of the log entry written for each event.
        events: Event types written to the log.
        identifier: Name of the event field holding the record identifier.
    """

    log_name: ClassVar[str] = ""
    events: ClassVar[tuple[type[Event], ...]] = ()
    identifier: ClassVar[str] = ""

    async def handle(self, event: Event) -> None:
        """Write the event to the application log.

        Args:
            event: Event being handled.
        """
        if not isinstance(event, self.events):
            return
        logger.info(
            self.log_name,
            event_name=event.event_name,
            **self.context(event),
        )

    def context(self, event: Event) -> dict[str, object]:
        """Return the identifying fields logged for ``event``.

        Args:
            event: Event being logged.

        Returns:
            The identifying fields logged for ``event``.
        """
        return {self.identifier: getattr(event, self.identifier)}
