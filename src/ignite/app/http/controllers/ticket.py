"""Support ticket API controller.

Authorization runs before the domain action is invoked.
"""

from typing import Annotated

from dishka import FromDishka
from fastapi import Query

from ignite.app.actions.add_ticket_message import AddTicketMessageAction
from ignite.app.actions.create_ticket import CreateTicketAction
from ignite.app.actions.update_ticket import UpdateTicketAction
from ignite.app.contracts.ticket_manager import TicketManager
from ignite.app.http.controllers.controller import Controller
from ignite.app.http.requests.store_ticket import StoreTicketRequest
from ignite.app.http.requests.store_ticket_message import (
    StoreTicketMessageRequest,
)
from ignite.app.http.requests.ticket_filters import TicketFiltersRequest
from ignite.app.http.requests.update_ticket import UpdateTicketRequest
from ignite.app.http.resources.ticket import TicketResource
from ignite.app.http.resources.ticket_message import TicketMessageResource
from ignite.app.http.resources.ticket_messages import TicketMessagesResource
from ignite.app.http.resources.ticket_status_history import (
    TicketStatusHistoryResource,
)
from ignite.app.http.resources.ticket_status_history_list import (
    TicketStatusHistoryListResource,
)
from ignite.app.http.resources.tickets import TicketsResource
from ignite.app.models.user import User
from ignite.app.policies.ticket import TicketPolicy
from ignite.app.support.ticket_filters import TicketChanges, TicketFilters


class TicketController(Controller):
    """Handle ticket creation, queue browsing, lifecycle, and conversation.

    Authorization runs before the domain action is invoked.
    """

    async def index(
        self,
        current: FromDishka[User],
        tickets: FromDishka[TicketManager],
        policy: FromDishka[TicketPolicy],
        filters: Annotated[TicketFiltersRequest, Query()],
    ) -> TicketsResource:
        """List only requester-owned or authorized queue tickets.

        Authorization runs before the domain action is invoked.
        """
        self.authorize(policy.view_any(current))
        records = await tickets.list(
            TicketFilters(
                viewer_id=current.id,
                staff=policy.is_staff(current),
                all_tickets=policy.can_list_all(current),
                page=filters.page(),
                status=filters.status,
                priority=filters.priority,
                search=filters.search,
            ),
        )
        return TicketsResource(
            data=[TicketResource.model_validate(record) for record in records],
        )

    async def store(
        self,
        request: StoreTicketRequest,
        current: FromDishka[User],
        action: FromDishka[CreateTicketAction],
        policy: FromDishka[TicketPolicy],
    ) -> TicketResource:
        """Create a ticket with a customer-visible opening message.

        Authorization runs before the domain action is invoked.
        """
        self.authorize(policy.create(current))
        record = await action.execute(
            requester_id=current.id,
            title=request.title,
            body=request.body,
            category=request.category,
        )
        return TicketResource.model_validate(record)

    async def show(
        self,
        ticket_id: int,
        current: FromDishka[User],
        tickets: FromDishka[TicketManager],
        policy: FromDishka[TicketPolicy],
    ) -> TicketResource:
        """Show a ticket without embedding conversation content.

        Authorization runs before the domain action is invoked.
        """
        record = await tickets.get(ticket_id)
        self.authorize(policy.view(current, record))
        return TicketResource.model_validate(record)

    async def update(
        self,
        ticket_id: int,
        request: UpdateTicketRequest,
        current: FromDishka[User],
        tickets: FromDishka[TicketManager],
        action: FromDishka[UpdateTicketAction],
        policy: FromDishka[TicketPolicy],
    ) -> TicketResource:
        """Update lifecycle and operational fields under ticket policy.

        Authorization runs before the domain action is invoked.
        """
        record = await tickets.get(ticket_id, for_update=True)
        self.authorize(policy.update(current, record))
        change_assignee = "assigned_to_id" in request.model_fields_set
        if change_assignee:
            self.authorize(
                policy.assign(
                    current,
                    record,
                    request.assigned_to_id,
                ),
            )
        updated = await action.execute(
            ticket_id,
            TicketChanges(
                actor_id=current.id,
                status=request.status,
                priority=request.priority,
                category=request.category,
                team=request.team,
                assigned_to_id=request.assigned_to_id,
                change_assignee=change_assignee,
                reason=request.reason,
            ),
        )
        return TicketResource.model_validate(updated)

    async def messages(
        self,
        ticket_id: int,
        current: FromDishka[User],
        tickets: FromDishka[TicketManager],
        policy: FromDishka[TicketPolicy],
    ) -> TicketMessagesResource:
        """List public messages and include private notes only for staff.

        Authorization runs before the domain action is invoked.
        """
        record = await tickets.get(ticket_id)
        self.authorize(policy.view(current, record))
        include_internal = policy.view_notes(current, record)
        messages = await tickets.messages(
            ticket_id,
            include_internal=include_internal,
        )
        return TicketMessagesResource(
            data=[
                TicketMessageResource.model_validate(message)
                for message in messages
            ],
        )

    async def add_message(
        self,
        ticket_id: int,
        request: StoreTicketMessageRequest,
        current: FromDishka[User],
        tickets: FromDishka[TicketManager],
        action: FromDishka[AddTicketMessageAction],
        policy: FromDishka[TicketPolicy],
    ) -> TicketMessageResource:
        """Add a public response or a policy-protected private note.

        Authorization runs before the domain action is invoked.
        """
        record = await tickets.get(ticket_id)
        allowed = (
            policy.create_note(current, record)
            if request.is_internal
            else policy.reply(current, record)
        )
        self.authorize(allowed)
        message = await action.execute(
            ticket_id,
            author_id=current.id,
            body=request.body,
            is_internal=request.is_internal,
        )
        return TicketMessageResource.model_validate(message)

    async def history(
        self,
        ticket_id: int,
        current: FromDishka[User],
        tickets: FromDishka[TicketManager],
        policy: FromDishka[TicketPolicy],
    ) -> TicketStatusHistoryListResource:
        """Return status transitions without internal reason text.

        Authorization runs before the domain action is invoked.
        """
        record = await tickets.get(ticket_id)
        self.authorize(policy.view(current, record))
        history = await tickets.status_history(ticket_id)
        return TicketStatusHistoryListResource(
            data=[
                TicketStatusHistoryResource.model_validate(item)
                for item in history
            ],
        )
