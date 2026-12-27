"""Application contract for managing support tickets.

Implementations preserve the ticket visibility and lifecycle guarantees.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ignite.app.models.ticket import Ticket
    from ignite.app.models.ticket_message import TicketMessage
    from ignite.app.models.ticket_status_history import TicketStatusHistory
    from ignite.app.support.ticket_filters import TicketChanges, TicketFilters


@runtime_checkable
class TicketManager(Protocol):
    """Use-case operations for support tickets and conversations.

    Implementations preserve the ticket visibility and lifecycle guarantees.
    """

    async def list(self, filters: TicketFilters) -> Sequence[Ticket]:
        """Return tickets visible under the supplied filters.

        Implementations preserve the ticket visibility and lifecycle guarantees.
        """
        ...

    async def get(
        self,
        ticket_id: int,
        *,
        for_update: bool = False,
    ) -> Ticket:
        """Return a ticket or raise a not-found error.

        Implementations preserve the ticket visibility and lifecycle guarantees.
        """
        ...

    async def create(
        self,
        *,
        requester_id: int,
        title: str,
        body: str,
        category: str | None = None,
    ) -> Ticket:
        """Create a ticket and its initial conversation.

        Implementations preserve the ticket visibility and lifecycle guarantees.
        """
        ...

    async def update(
        self,
        ticket_id: int,
        changes: TicketChanges,
    ) -> Ticket:
        """Apply lifecycle and operational changes.

        Implementations preserve the ticket visibility and lifecycle guarantees.
        """
        ...

    async def messages(
        self,
        ticket_id: int,
        *,
        include_internal: bool,
    ) -> Sequence[TicketMessage]:
        """List conversation entries, optionally including private notes.

        Implementations preserve the ticket visibility and lifecycle guarantees.
        """
        ...

    async def add_message(
        self,
        ticket_id: int,
        *,
        author_id: int,
        body: str,
        is_internal: bool,
    ) -> TicketMessage:
        """Append a public response or internal note.

        Implementations preserve the ticket visibility and lifecycle guarantees.
        """
        ...

    async def status_history(
        self,
        ticket_id: int,
    ) -> Sequence[TicketStatusHistory]:
        """Return status transition history.

        Implementations preserve the ticket visibility and lifecycle guarantees.
        """
        ...
