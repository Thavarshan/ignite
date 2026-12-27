"""Update support ticket action.

The action delegates domain rules to the ticket manager.
"""

from ignite.app.contracts.ticket_manager import TicketManager
from ignite.app.models.ticket import Ticket
from ignite.app.support.ticket_filters import TicketChanges


class UpdateTicketAction:
    """Apply a policy-authorized ticket update.

    The action delegates domain rules to the ticket manager.
    """

    def __init__(self, tickets: TicketManager) -> None:
        """Store the ticket manager.

        The action delegates domain rules to the ticket manager.
        """
        self.tickets = tickets

    async def execute(
        self,
        ticket_id: int,
        changes: TicketChanges,
    ) -> Ticket:
        """Update and return a support ticket.

        The action delegates domain rules to the ticket manager.
        """
        return await self.tickets.update(ticket_id, changes)
