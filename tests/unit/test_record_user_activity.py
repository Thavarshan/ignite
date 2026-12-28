"""Tests for translating domain events into safe activity rows."""

from collections.abc import Mapping, Sequence
from datetime import datetime
from uuid import UUID

from ignite.app.contracts.activity_manager import ActivityEntry
from ignite.app.events import (
    PasswordChanged,
    PasswordResetRequested,
    ReplyCreated,
    RoleAssigned,
    ThreadCreated,
    TicketAssigned,
    TicketCreated,
    TicketMessageCreated,
    TicketUpdated,
    UserUpdated,
)
from ignite.app.listeners.record_user_activity import RecordUserActivity
from ignite.app.pagination.page import Page


class RecordingActivityManager:
    """Capture recorded entries for listener tests."""

    def __init__(self) -> None:
        """Start with no captured entries."""
        self.entries: list[dict[str, object]] = []

    async def record(
        self,
        *,
        event_id: UUID,
        user_id: int,
        actor_user_id: int | None,
        action: str,
        details: Mapping[str, object] | None,
        occurred_at: datetime,
    ) -> None:
        """Capture one activity entry."""
        self.entries.append(
            {
                "event_id": event_id,
                "user_id": user_id,
                "actor_user_id": actor_user_id,
                "action": action,
                "details": details,
                "occurred_at": occurred_at,
            },
        )

    async def list_for_user(
        self,
        user_id: int,
        page: Page | None = None,
    ) -> Sequence[ActivityEntry]:
        """Return no activity entries."""
        return ()

    async def count_for_user(self, user_id: int) -> int:
        """Return an empty activity count."""
        return 0


async def test_account_updates_do_not_copy_private_fields() -> None:
    """Keep email values out of recorded account activity."""
    activities = RecordingActivityManager()
    listener = RecordUserActivity(activities)

    await listener.handle(
        UserUpdated(
            user_id=7,
            name="Ada",
            email="ada@example.com",
            actor_user_id=7,
        ),
    )

    entry = activities.entries[0]
    assert entry["action"] == "account.updated"
    assert entry["actor_user_id"] == 7
    assert entry["details"] is None
    assert "ada@example.com" not in str(entry)


async def test_password_activity_keeps_only_the_change_method() -> None:
    """Never persist passwords or reset tokens in activity details."""
    activities = RecordingActivityManager()
    listener = RecordUserActivity(activities)

    await listener.handle(
        PasswordChanged(
            user_id=7,
            method="password_reset",
            actor_user_id=7,
        ),
    )

    assert activities.entries[0]["details"] == {"method": "password_reset"}
    assert "password123" not in str(activities.entries)
    assert "reset-token" not in str(activities.entries)


async def test_password_reset_requests_are_recorded_without_tokens() -> None:
    """Record reset requests without storing a reset token."""
    activities = RecordingActivityManager()
    listener = RecordUserActivity(activities)

    await listener.handle(PasswordResetRequested(user_id=7))

    assert (
        activities.entries[0]["action"] == "security.password_reset_requested"
    )
    assert activities.entries[0]["details"] is None


async def test_forum_activity_omits_reply_bodies_and_unused_ids() -> None:
    """Keep reply bodies and unrelated identifiers out of activity details."""
    activities = RecordingActivityManager()
    listener = RecordUserActivity(activities)

    await listener.handle(
        ThreadCreated(
            thread_id=12,
            title="A public discussion",
            slug="public-discussion",
            channel_id=3,
            user_id=7,
        ),
    )
    await listener.handle(ReplyCreated(reply_id=13, thread_id=12, user_id=7))
    await listener.handle(RoleAssigned(user_id=7, role_id=4))

    assert activities.entries[0]["details"] == {"title": "A public discussion"}
    assert activities.entries[1]["details"] is None
    assert activities.entries[2]["details"] is None


async def test_ticket_creation_activity_records_safe_details() -> None:
    """Record the ticket title but never copy its opening message."""
    activities = RecordingActivityManager()
    listener = RecordUserActivity(activities)

    await listener.handle(
        TicketCreated(
            ticket_id=18,
            title="Unable to access account",
            user_id=7,
        ),
    )

    entry = activities.entries[0]
    assert entry["user_id"] == 7
    assert entry["actor_user_id"] == 7
    assert entry["action"] == "support.ticket_created"
    assert entry["details"] == {"title": "Unable to access account"}
    assert "opening message" not in str(entry)


async def test_ticket_lifecycle_activity_records_safe_details() -> None:
    """Record ticket lifecycle and message events with safe identifiers."""
    activities = RecordingActivityManager()
    listener = RecordUserActivity(activities)

    await listener.handle(
        TicketUpdated(
            ticket_id=18,
            user_id=7,
            status="resolved",
            priority="urgent",
            category="billing",
            team="tier2",
            actor_user_id=3,
        ),
    )
    await listener.handle(
        TicketAssigned(
            ticket_id=18,
            user_id=7,
            assigned_to_id=5,
            actor_user_id=3,
        ),
    )
    await listener.handle(
        TicketAssigned(
            ticket_id=18,
            user_id=7,
            assigned_to_id=None,
            actor_user_id=3,
        ),
    )
    await listener.handle(
        TicketMessageCreated(
            ticket_id=18,
            message_id=42,
            user_id=7,
            is_internal=False,
            actor_user_id=7,
        ),
    )
    await listener.handle(
        TicketMessageCreated(
            ticket_id=18,
            message_id=43,
            user_id=5,
            is_internal=True,
            actor_user_id=5,
        ),
    )

    assert len(activities.entries) == 5
    assert activities.entries[0]["action"] == "support.ticket_updated"
    assert activities.entries[0]["details"] == {
        "ticket_id": 18,
        "status": "resolved",
        "priority": "urgent",
        "category": "billing",
        "team": "tier2",
    }
    assert activities.entries[0]["actor_user_id"] == 3

    assert activities.entries[1]["action"] == "support.ticket_assigned"
    assert activities.entries[1]["details"] == {
        "ticket_id": 18,
        "assigned_to_id": 5,
    }

    assert activities.entries[2]["action"] == "support.ticket_unassigned"
    assert activities.entries[2]["details"] == {"ticket_id": 18}

    assert activities.entries[3]["action"] == "support.ticket_message_created"
    assert activities.entries[3]["details"] == {"ticket_id": 18}

    assert activities.entries[4]["action"] == "support.ticket_note_created"
    assert activities.entries[4]["details"] == {"ticket_id": 18}
    assert activities.entries[4]["user_id"] == 5
