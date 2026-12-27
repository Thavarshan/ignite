"""Persistence contract for support tickets.

Implementations preserve the ticket visibility and lifecycle guarantees.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ignite.app.models.ticket import Ticket
    from ignite.app.models.ticket_message import TicketMessage
    from ignite.app.models.ticket_status_history import TicketStatusHistory
    from ignite.app.support.ticket_filters import TicketFilters


@runtime_checkable
class TicketRepository(Protocol):
    """Read and persist support tickets and their conversation records.

    Implementations preserve the ticket visibility and lifecycle guarantees.
    """

    async def find(
        self,
        identifier: int,
        *,
        for_update: bool = False,
    ) -> Ticket | None:
        """Load one ticket, optionally locking it for a write.

        Implementations preserve the ticket visibility and lifecycle guarantees.
        """
        ...

    async def list(self, filters: TicketFilters) -> Sequence[Ticket]:
        """Return one filtered and visibility-scoped page.

        Implementations preserve the ticket visibility and lifecycle guarantees.
        """
        ...

    async def add(self, instance: Ticket) -> Ticket:
        """Persist and return a new ticket.

        Implementations preserve the ticket visibility and lifecycle guarantees.
        """
        ...

    async def save(self, instance: Ticket) -> Ticket:
        """Persist changes to an existing ticket.

        Implementations preserve the ticket visibility and lifecycle guarantees.
        """
        ...

    async def messages(
        self,
        ticket_id: int,
        *,
        include_internal: bool,
    ) -> Sequence[TicketMessage]:
        """Read visible conversation entries for a ticket.

        Implementations preserve the ticket visibility and lifecycle guarantees.
        """
        ...

    async def add_message(self, instance: TicketMessage) -> TicketMessage:
        """Persist and return a conversation entry.

        Implementations preserve the ticket visibility and lifecycle guarantees.
        """
        ...

    async def status_history(
        self,
        ticket_id: int,
    ) -> Sequence[TicketStatusHistory]:
        """Read ticket lifecycle transitions in order.

        Implementations preserve the ticket visibility and lifecycle guarantees.
        """
        ...
