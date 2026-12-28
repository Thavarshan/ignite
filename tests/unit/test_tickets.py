"""Tests for ticket lifecycle, conversation privacy, and policy boundaries."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from ignite.app.enums.role import Role
from ignite.app.enums.ticket_priority import TicketPriority
from ignite.app.enums.ticket_status import TicketStatus
from ignite.app.exceptions import (
    InvalidTicketAssigneeError,
    InvalidTicketTransitionError,
)
from ignite.app.models.ticket import Ticket
from ignite.app.models.user import User
from ignite.app.policies.access import attach_permissions
from ignite.app.policies.ticket import TicketPolicy
from ignite.app.repositories.role import SqlRoleRepository
from ignite.app.repositories.ticket import SqlTicketRepository
from ignite.app.services.ticket import TicketService
from ignite.app.support.ticket_filters import TicketChanges
from tests.unit.fakes import RecordingDispatcher, build_user_service

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


def make_user(
    user_id: int,
    *,
    roles: tuple[str, ...] = (),
    permissions: tuple[str, ...] = (),
) -> User:
    """Build an authenticated user snapshot for policy tests."""
    return attach_permissions(
        User(
            id=user_id,
            name=f"user{user_id}",
            username=f"user-{user_id}",
            email=f"user{user_id}@example.com",
            password="hash",
        ),
        roles=roles,
        permissions=permissions,
    )


def test_ticket_policy_scopes_customers_and_agent_queue() -> None:
    """Customers see their tickets while agents see their permitted queue."""
    policy = TicketPolicy()
    ticket = Ticket(
        id=1,
        requester_id=2,
        assigned_to_id=None,
        title="Login trouble",
    )
    another_agent_ticket = Ticket(
        id=2,
        requester_id=2,
        assigned_to_id=6,
        title="Already assigned",
    )
    customer = make_user(2, permissions=("tickets:read", "tickets:create"))
    other_customer = make_user(
        3,
        permissions=("tickets:read", "tickets:create"),
    )
    agent = make_user(
        4,
        roles=(Role.AGENT.value,),
        permissions=("tickets:read", "tickets:update"),
    )
    lead = make_user(
        5,
        roles=(Role.AGENT.value,),
        permissions=("tickets:read", "tickets:update", "tickets:assign"),
    )

    assert policy.view(customer, ticket)
    assert not policy.view(other_customer, ticket)
    assert policy.view(agent, ticket)
    assert not policy.view(agent, another_agent_ticket)
    assert policy.view(lead, another_agent_ticket)
    assert policy.assign(agent, ticket, 4)
    assert not policy.assign(agent, ticket, 6)
    assert not policy.assign(agent, another_agent_ticket, None)
    assert policy.assign(lead, another_agent_ticket, None)
    assert not policy.can_list_all(agent)
    assert policy.can_list_all(lead)


async def test_ticket_service_enforces_transitions_and_records_history(
    session: AsyncSession,
) -> None:
    """Persist valid status transitions and reject invalid transitions."""
    owner = await build_user_service(session, RecordingDispatcher()).create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    events = RecordingDispatcher()
    service = TicketService(
        SqlTicketRepository(session),
        SqlRoleRepository(session),
        events,
    )
    ticket = await service.create(
        requester_id=owner.id,
        title="Cannot sign in",
        body="The login page rejects my password.",
        category="account",
    )

    assert ticket.id > 0
    assert ticket.status == TicketStatus.OPEN.value
    assert ticket.priority == TicketPriority.NORMAL.value
    assert ticket.conversation.messages[0].body == (
        "The login page rejects my password."
    )
    assert ticket.conversation.messages[0].is_internal is False
    assert len(events.events) == 1
    assert events.events[0].event_name == "TicketCreated"
    assert events.events[0].actor_user_id == owner.id

    resolved = await service.update(
        ticket.id,
        changes=TicketChanges(
            actor_id=owner.id,
            status=TicketStatus.RESOLVED,
        ),
    )
    assert resolved.resolved_at is not None
    assert resolved.status == TicketStatus.RESOLVED.value

    reopened = await service.update(
        ticket.id,
        changes=TicketChanges(
            actor_id=owner.id,
            status=TicketStatus.OPEN,
            priority=TicketPriority.HIGH,
        ),
    )
    assert reopened.status == TicketStatus.OPEN.value
    assert reopened.resolved_at is None
    assert reopened.priority == TicketPriority.HIGH.value
    count_before = len(events.events)
    await service.update(
        ticket.id,
        changes=TicketChanges(
            actor_id=owner.id,
            priority=TicketPriority.HIGH,
        ),
    )
    assert len(events.events) == count_before
    history = await service.status_history(ticket.id)
    assert [(item.from_status, item.to_status) for item in history] == [
        (None, TicketStatus.OPEN.value),
        (TicketStatus.OPEN.value, TicketStatus.RESOLVED.value),
        (TicketStatus.RESOLVED.value, TicketStatus.OPEN.value),
    ]

    closed = await service.update(
        ticket.id,
        changes=TicketChanges(
            actor_id=owner.id,
            status=TicketStatus.CLOSED,
        ),
    )
    assert closed.closed_at is not None
    assert any(e.event_name == "TicketUpdated" for e in events.events)
    with pytest.raises(InvalidTicketTransitionError):
        await service.update(
            ticket.id,
            changes=TicketChanges(
                actor_id=owner.id,
                status=TicketStatus.RESOLVED,
            ),
        )


async def test_ticket_service_only_assigns_to_agents(
    session: AsyncSession,
) -> None:
    """Reject a customer account as an assigned agent."""
    users = build_user_service(session, RecordingDispatcher())
    requester = await users.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    assignee = await users.create(
        name="Grace",
        email="grace@example.com",
        password="password123",
    )
    service = TicketService(
        SqlTicketRepository(session),
        SqlRoleRepository(session),
        RecordingDispatcher(),
    )
    ticket = await service.create(
        requester_id=requester.id,
        title="Need help",
        body="Please help.",
    )
    with pytest.raises(InvalidTicketAssigneeError):
        await service.update(
            ticket.id,
            changes=TicketChanges(
                actor_id=requester.id,
                assigned_to_id=assignee.id,
                change_assignee=True,
            ),
        )


async def test_ticket_private_notes_are_filtered_in_repository(
    session: AsyncSession,
) -> None:
    """Never return private notes to the customer message query."""
    owner = await build_user_service(session, RecordingDispatcher()).create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    dispatcher = RecordingDispatcher()
    service = TicketService(
        SqlTicketRepository(session),
        SqlRoleRepository(session),
        dispatcher,
    )
    ticket = await service.create(
        requester_id=owner.id,
        title="Shipping issue",
        body="My order has not arrived.",
    )
    await service.add_message(
        ticket.id,
        author_id=owner.id,
        body="Internal diagnostic details",
        is_internal=True,
    )
    assert any(
        e.event_name == "TicketMessageCreated"
        and getattr(e, "is_internal", False)
        for e in dispatcher.events
    )
    public_messages = await service.messages(
        ticket.id,
        include_internal=False,
    )
    all_messages = await service.messages(
        ticket.id,
        include_internal=True,
    )

    assert [message.body for message in public_messages] == [
        "My order has not arrived.",
    ]
    assert [message.body for message in all_messages] == [
        "My order has not arrived.",
        "Internal diagnostic details",
    ]
