"""SQLAlchemy persistence operations for support tickets.

Visibility and private-note filtering are enforced in SQL.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import or_, select
from sqlalchemy.orm import selectinload

from ignite.app.contracts.ticket_repository import TicketRepository
from ignite.app.models.ticket import Ticket
from ignite.app.models.ticket_conversation import TicketConversation
from ignite.app.models.ticket_message import TicketMessage
from ignite.app.models.ticket_status_history import TicketStatusHistory
from ignite.app.repositories.pagination import paginate
from ignite.app.repositories.repository import Repository

if TYPE_CHECKING:
    from collections.abc import Sequence
    from uuid import UUID

    from ignite.app.support.ticket_filters import TicketFilters


class SqlTicketRepository(Repository[Ticket], TicketRepository):
    """Persist tickets, messages, and status history in the request session.

    Visibility and private-note filtering are enforced in SQL.
    """

    model = Ticket

    async def find(
        self,
        identifier: int | UUID,
        *,
        for_update: bool = False,
    ) -> Ticket | None:
        """Load a ticket with its private conversation and status history.

        Visibility and private-note filtering are enforced in SQL.
        """
        if not isinstance(identifier, int):
            return None
        statement = (
            select(Ticket)
            .where(Ticket.id == identifier)
            .options(
                selectinload(Ticket.requester),
                selectinload(Ticket.assigned_to),
                selectinload(Ticket.conversation)
                .selectinload(TicketConversation.messages)
                .selectinload(TicketMessage.author),
                selectinload(Ticket.status_history).selectinload(
                    TicketStatusHistory.actor,
                ),
            )
        )
        if for_update:
            statement = statement.with_for_update().execution_options(
                populate_existing=True,
            )
        return (await self.session.scalars(statement)).one_or_none()

    async def list(self, filters: TicketFilters) -> Sequence[Ticket]:
        """Return only tickets visible to the viewer, with optional filters.

        Visibility and private-note filtering are enforced in SQL.
        """
        statement = select(Ticket).options(
            selectinload(Ticket.requester),
            selectinload(Ticket.assigned_to),
        )
        if not filters.all_tickets:
            if filters.staff:
                statement = statement.where(
                    or_(
                        Ticket.requester_id == filters.viewer_id,
                        Ticket.assigned_to_id == filters.viewer_id,
                        Ticket.assigned_to_id.is_(None),
                    ),
                )
            else:
                statement = statement.where(
                    Ticket.requester_id == filters.viewer_id,
                )
        if filters.status is not None:
            statement = statement.where(
                Ticket.status == filters.status.value,
            )
        if filters.priority is not None:
            statement = statement.where(
                Ticket.priority == filters.priority.value,
            )
        if filters.search:
            pattern = f"%{filters.search}%"
            statement = statement.where(
                or_(
                    Ticket.title.ilike(pattern),
                    Ticket.category.ilike(pattern),
                    Ticket.team.ilike(pattern),
                ),
            )
        statement = paginate(
            statement.order_by(Ticket.updated_at.desc(), Ticket.id.desc()),
            filters.page,
        )
        return list((await self.session.scalars(statement)).all())

    async def messages(
        self,
        ticket_id: int,
        *,
        include_internal: bool,
    ) -> Sequence[TicketMessage]:
        """Read messages and omit private notes when requested.

        Visibility and private-note filtering are enforced in SQL.
        """
        statement = (
            select(TicketMessage)
            .join(TicketConversation)
            .where(TicketConversation.ticket_id == ticket_id)
            .options(selectinload(TicketMessage.author))
            .order_by(TicketMessage.id)
        )
        if not include_internal:
            statement = statement.where(TicketMessage.is_internal.is_(False))
        return list((await self.session.scalars(statement)).all())

    async def add_message(self, instance: TicketMessage) -> TicketMessage:
        """Persist a message or internal note.

        Visibility and private-note filtering are enforced in SQL.
        """
        async with self.transaction():
            self.session.add(instance)
            await self.session.flush()
        await self.session.refresh(instance)
        result = await self.session.scalars(
            select(TicketMessage)
            .where(TicketMessage.id == instance.id)
            .options(selectinload(TicketMessage.author)),
        )
        return result.one()

    async def status_history(
        self,
        ticket_id: int,
    ) -> Sequence[TicketStatusHistory]:
        """Return status transitions in creation order.

        Visibility and private-note filtering are enforced in SQL.
        """
        result = await self.session.scalars(
            select(TicketStatusHistory)
            .where(TicketStatusHistory.ticket_id == ticket_id)
            .options(selectinload(TicketStatusHistory.actor))
            .order_by(TicketStatusHistory.id),
        )
        return list(result.all())
