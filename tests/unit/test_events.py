"""Tests for domain events and the dispatcher."""

from datetime import UTC, datetime

from ignite.app import events
from ignite.app.events import (
    DeferredEventDispatcher,
    Event,
    SyncEventDispatcher,
    UserRegistered,
    UserUpdated,
)
from ignite.app.events.codec import deserialize
from ignite.bootstrap import create_container
from tests.unit.fakes import MemoryOutbox, RecordingDispatcher


def test_event_exposes_name_and_timestamp() -> None:
    """Expose the concrete event name and an aware timestamp."""
    event = UserRegistered(user_id=1, name="Ada", email="ada@example.com")

    assert event.event_name == "UserRegistered"
    assert event.occurred_at.tzinfo is UTC
    assert isinstance(event.occurred_at, datetime)


def test_legacy_event_payload_gets_a_stable_identifier() -> None:
    """Keep old outbox rows idempotent when they lack an event identifier."""
    payload = {
        "occurred_at": "2026-12-22T12:00:00+00:00",
        "user_id": 5,
        "name": "Ada",
        "email": "ada@example.com",
    }

    first = deserialize("UserRegistered", payload)
    second = deserialize("UserRegistered", payload)

    assert first.event_id == second.event_id


async def test_dispatcher_calls_listeners_in_order() -> None:
    """Call every listener for an event, in registration order."""
    calls: list[str] = []

    class First:
        async def handle(self, event: Event) -> None:
            calls.append("first")

    class Second:
        async def handle(self, event: Event) -> None:
            calls.append("second")

    dispatcher = SyncEventDispatcher(
        {UserRegistered: [First(), Second()]},
    )

    await dispatcher.dispatch(
        UserRegistered(user_id=1, name="Ada", email="ada@example.com"),
    )

    assert calls == ["first", "second"]


async def test_dispatcher_ignores_unknown_events() -> None:
    """Do nothing when no listener is registered for an event."""
    dispatcher = SyncEventDispatcher({})

    await dispatcher.dispatch(
        UserUpdated(user_id=1, name="Ada", email="ada@example.com"),
    )


async def test_recording_dispatcher_captures_events() -> None:
    """Record events in the test double."""
    dispatcher = RecordingDispatcher()
    event = UserUpdated(user_id=1, name="Ada", email="ada@example.com")

    await dispatcher.dispatch(event)

    assert dispatcher.events == [event]


async def test_dispatcher_isolates_failing_listeners() -> None:
    """Keep calling later listeners when one listener raises."""
    calls: list[str] = []

    class Failing:
        async def handle(self, event: Event) -> None:
            message = "listener failed"
            raise RuntimeError(message)

    class Recording:
        async def handle(self, event: Event) -> None:
            calls.append("recording")

    dispatcher = SyncEventDispatcher(
        {UserRegistered: [Failing(), Recording()]},
    )

    await dispatcher.dispatch(
        UserRegistered(user_id=1, name="Ada", email="ada@example.com"),
    )

    assert calls == ["recording"]


async def test_deferred_dispatcher_delivers_only_on_flush() -> None:
    """Hold events until the request's transaction has committed."""
    recorder = RecordingDispatcher()
    outbox = MemoryOutbox()
    deferred = DeferredEventDispatcher(recorder, outbox)
    event = UserUpdated(user_id=1, name="Ada", email="ada@example.com")

    await deferred.dispatch(event)
    assert recorder.events == []
    assert [record.name for record in outbox.records] == ["UserUpdated"]
    assert [r.delivered_at for r in outbox.records] == [None]

    await deferred.flush()
    assert recorder.events == [event]
    assert [r.delivered_at is not None for r in outbox.records] == [True]

    await deferred.flush()
    assert recorder.events == [event]


async def test_deferred_dispatcher_leaves_failed_deliveries_for_the_relay() -> (
    None
):
    """Keep an event undelivered when delivery fails, and deliver the rest."""

    class FailsOnce(RecordingDispatcher):
        async def dispatch(self, event: Event) -> None:
            if not isinstance(event, UserUpdated):
                await super().dispatch(event)
                return
            message = "listener bus down"
            raise RuntimeError(message)

    recorder = FailsOnce()
    outbox = MemoryOutbox()
    deferred = DeferredEventDispatcher(recorder, outbox)
    failing = UserUpdated(user_id=1, name="Ada", email="ada@example.com")
    fine = UserRegistered(user_id=2, name="Grace", email="grace@example.com")
    await deferred.dispatch(failing)
    await deferred.dispatch(fine)

    await deferred.flush()

    assert recorder.events == [fine]
    assert [r.delivered_at is None for r in outbox.records] == [True, False]


async def test_deferred_dispatcher_discards_held_events() -> None:
    """Drop events whose transaction was rolled back."""
    recorder = RecordingDispatcher()
    deferred = DeferredEventDispatcher(recorder, MemoryOutbox())
    await deferred.dispatch(
        UserUpdated(user_id=1, name="Ada", email="ada@example.com"),
    )

    deferred.discard()
    await deferred.flush()

    assert recorder.events == []


async def test_every_domain_event_has_listeners() -> None:
    """Wire every domain event to at least one listener in the container."""
    container = create_container()
    try:
        async with container() as request:
            dispatcher = await request.get(SyncEventDispatcher)
            for name in events.__all__:
                event = getattr(events, name)
                if (
                    isinstance(event, type)
                    and issubclass(event, Event)
                    and event is not Event
                ):
                    assert dispatcher.listeners_for(event), name
    finally:
        await container.close()
