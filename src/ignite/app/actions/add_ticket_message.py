"""Add a message to a support ticket conversation.

The action delegates domain rules to the ticket manager.
"""

from ignite.app.contracts.ticket_manager import TicketManager
from ignite.app.models.ticket_message import TicketMessage


class AddTicketMessageAction:
    """Append a public message or private staff note.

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
        *,
        author_id: int,
        body: str,
        is_internal: bool,
    ) -> TicketMessage:
        """Create and return a conversation message.

        The action delegates domain rules to the ticket manager.
        """
        return await self.tickets.add_message(
            ticket_id,
            author_id=author_id,
            body=body,
            is_internal=is_internal,
        )
