"""Create support ticket action.

The action delegates domain rules to the ticket manager.
"""

from ignite.app.contracts.ticket_manager import TicketManager
from ignite.app.models.ticket import Ticket


class CreateTicketAction:
    """Create a ticket from delivery-layer values.

    The action delegates domain rules to the ticket manager.
    """

    def __init__(self, tickets: TicketManager) -> None:
        """Store the ticket manager.

        The action delegates domain rules to the ticket manager.
        """
        self.tickets = tickets

    async def execute(
        self,
        *,
        requester_id: int,
        title: str,
        body: str,
        category: str | None = None,
    ) -> Ticket:
        """Create and return a support ticket.

        The action delegates domain rules to the ticket manager.
        """
        return await self.tickets.create(
            requester_id=requester_id,
            title=title,
            body=body,
            category=category,
        )
