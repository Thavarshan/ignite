"""Tests for the event outbox, its codec and the relay."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from ignite.app.events import (
    DeferredEventDispatcher,
    Event,
    OutboxRelay,
    UserRegistered,
    UserUpdated,
)
from ignite.app.events.codec import deserialize, serialize
from ignite.app.models.outbox_event import OutboxEventRecord
from ignite.app.repositories.outbox import SqlOutboxRepository
from ignite.app.support.repository import Config
from tests.unit.fakes import MemoryOutbox, RecordingDispatcher

CONFIG = Config(
    {
        "events": {
            "outbox": {
                "grace_seconds": 60,
                "batch_size": 10,
                "retention_seconds": 3600,
            },
        },
    },
)


def test_codec_round_trips_an_event() -> None:
    """Restore an event with the same fields and timestamp."""
    event = UserRegistered(user_id=1, name="Ada", email="ada@example.com")

    stored = serialize(event)

    assert isinstance(stored["occurred_at"], str)
    assert deserialize("UserRegistered", stored) == event


def test_codec_rejects_unknown_events() -> None:
    """Refuse a stored event whose class no longer exists."""
    with pytest.raises(LookupError, match="Unknown event type"):
        deserialize("NoSuchEvent", {})


async def _store(
    session: AsyncSession,
    event: Event,
    *,
    age: timedelta = timedelta(0),
    delivered: bool = False,
) -> OutboxEventRecord:
    """Store ``event`` in the outbox as if it were raised ``age`` ago."""
    repository = SqlOutboxRepository(session)
    record = repository.stage(event)
    record.created_at = datetime.now(UTC) - age
    if delivered:
        record.delivered_at = datetime.now(UTC) - age
    await session.flush()
    return record


async def test_outbox_stores_events_with_the_transaction(
    engine: AsyncEngine,
) -> None:
    """Keep an event only when the transaction that raised it commits."""
    event = UserUpdated(user_id=1, name="Ada", email="ada@example.com")

    async with AsyncSession(engine) as rolled_back:
        await _store(rolled_back, event)
        await rolled_back.rollback()
    async with AsyncSession(engine) as kept:
        await _store(kept, event)
        await kept.commit()

    async with AsyncSession(engine) as check:
        stored = await SqlOutboxRepository(check).all()
    assert [record.name for record in stored] == ["UserUpdated"]
    assert stored[0].delivered_at is None


async def test_due_returns_only_old_undelivered_events(
    session: AsyncSession,
) -> None:
    """Skip delivered events and events too new to have been delivered."""
    event = UserUpdated(user_id=1, name="Ada", email="ada@example.com")
    old = await _store(session, event, age=timedelta(minutes=5))
    await _store(session, event, age=timedelta(minutes=5), delivered=True)
    await _store(session, event, age=timedelta(seconds=1))

    due = await SqlOutboxRepository(session).due(grace=60, limit=10)

    assert [record.id for record in due] == [old.id]


async def test_due_respects_the_limit_and_orders_oldest_first(
    session: AsyncSession,
) -> None:
    """Return the oldest events first, up to the batch size."""
    event = UserUpdated(user_id=1, name="Ada", email="ada@example.com")
    newest = await _store(session, event, age=timedelta(minutes=2))
    oldest = await _store(session, event, age=timedelta(minutes=9))
    await _store(session, event, age=timedelta(minutes=5))

    due = await SqlOutboxRepository(session).due(grace=60, limit=2)

    assert len(due) == 2
    assert due[0].id == oldest.id
    assert newest.id not in {record.id for record in due}


async def test_relay_delivers_stored_events_and_marks_them(
    session: AsyncSession,
) -> None:
    """Deliver an event a crashed request never delivered."""
    event = UserRegistered(user_id=7, name="Ada", email="ada@example.com")
    record = await _store(session, event, age=timedelta(minutes=5))
    recorder = RecordingDispatcher()
    relay = OutboxRelay(SqlOutboxRepository(session), recorder, CONFIG)

    assert await relay.relay() == 1

    assert recorder.events == [event]
    assert record.delivered_at is not None
    assert record.attempts == 1
    assert await relay.relay() == 0
    assert recorder.events == [event]


async def test_relay_keeps_events_that_fail_for_the_next_pass(
    session: AsyncSession,
) -> None:
    """Keep an event, and count the attempt, when its delivery fails."""

    class Broken(RecordingDispatcher):
        async def dispatch(self, event: Event) -> None:
            message = "bus down"
            raise RuntimeError(message)

    record = await _store(
        session,
        UserUpdated(user_id=1, name="Ada", email="ada@example.com"),
        age=timedelta(minutes=5),
    )
    relay = OutboxRelay(SqlOutboxRepository(session), Broken(), CONFIG)

    assert await relay.relay() == 0

    assert record.delivered_at is None
    assert record.attempts == 1


async def test_relay_skips_events_that_cannot_be_restored(
    session: AsyncSession,
) -> None:
    """Keep going past a stored event whose class no longer exists."""
    broken = OutboxEventRecord(name="Gone", payload={})
    broken.created_at = datetime.now(UTC) - timedelta(minutes=5)
    session.add(broken)
    await session.flush()
    good = await _store(
        session,
        UserUpdated(user_id=1, name="Ada", email="ada@example.com"),
        age=timedelta(minutes=4),
    )
    relay = OutboxRelay(
        SqlOutboxRepository(session),
        RecordingDispatcher(),
        CONFIG,
    )

    assert await relay.relay() == 1

    assert broken.delivered_at is None
    assert good.delivered_at is not None


async def test_relay_prunes_old_delivered_events(session: AsyncSession) -> None:
    """Delete delivered events once they are past their retention."""
    event = UserUpdated(user_id=1, name="Ada", email="ada@example.com")
    await _store(session, event, age=timedelta(hours=3), delivered=True)
    recent = await _store(
        session, event, age=timedelta(minutes=5), delivered=True
    )
    repository = SqlOutboxRepository(session)
    relay = OutboxRelay(repository, RecordingDispatcher(), CONFIG)

    await relay.relay()

    assert [record.id for record in await repository.all()] == [recent.id]


async def test_dispatch_then_flush_delivers_and_marks_in_the_database(
    session: AsyncSession,
) -> None:
    """Store, deliver and mark an event through the real outbox."""
    recorder = RecordingDispatcher()
    repository = SqlOutboxRepository(session)
    deferred = DeferredEventDispatcher(recorder, repository)
    event = UserUpdated(user_id=1, name="Ada", email="ada@example.com")

    await deferred.dispatch(event)
    await session.flush()
    await deferred.flush()

    stored = await repository.all()
    assert recorder.events == [event]
    assert [record.delivered_at is not None for record in stored] == [True]


def test_memory_outbox_is_a_usable_store() -> None:
    """Keep the test double honest about the contract it implements."""
    assert MemoryOutbox().records == []
