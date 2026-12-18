"""Tests for the forum domain, policies, services, actions and factories."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

import pytest
from pydantic import ValidationError

from ignite.app.actions.create_channel import CreateChannelAction
from ignite.app.actions.create_reply import CreateReplyAction
from ignite.app.actions.create_thread import CreateThreadAction
from ignite.app.actions.delete_channel import DeleteChannelAction
from ignite.app.actions.delete_reply import DeleteReplyAction
from ignite.app.actions.delete_thread import DeleteThreadAction
from ignite.app.actions.update_channel import UpdateChannelAction
from ignite.app.actions.update_reply import UpdateReplyAction
from ignite.app.actions.update_thread import UpdateThreadAction
from ignite.app.contracts import (
    ChannelManager,
    ChannelRepository,
    ReplyManager,
    ReplyRepository,
    ThreadManager,
    ThreadRepository,
)
from ignite.app.events import (
    ChannelCreated,
    ChannelDeleted,
    ChannelUpdated,
    ReplyCreated,
    ReplyDeleted,
    ReplyUpdated,
    ThreadCreated,
    ThreadDeleted,
    ThreadUpdated,
)
from ignite.app.exceptions import (
    ChannelNotFoundError,
    ChannelSlugAlreadyTakenError,
    ReplyNotFoundError,
    ReservedChannelError,
    ThreadNotFoundError,
    ThreadSlugAlreadyTakenError,
)
from ignite.app.http.requests.store_channel import StoreChannelRequest
from ignite.app.http.requests.store_reply import StoreReplyRequest
from ignite.app.http.requests.store_thread import StoreThreadRequest
from ignite.app.http.requests.update_channel import UpdateChannelRequest
from ignite.app.http.requests.update_reply import UpdateReplyRequest
from ignite.app.http.requests.update_thread import UpdateThreadRequest
from ignite.app.http.resources.channel import ChannelResource
from ignite.app.http.resources.channels import ChannelsResource
from ignite.app.http.resources.replies import RepliesResource
from ignite.app.http.resources.reply import ReplyResource
from ignite.app.http.resources.thread import ThreadResource
from ignite.app.http.resources.threads import ThreadsResource
from ignite.app.models.channel import Channel
from ignite.app.models.reply import Reply
from ignite.app.models.thread import Thread
from ignite.app.models.user import User
from ignite.app.policies import ChannelPolicy, ReplyPolicy, ThreadPolicy
from ignite.app.policies.access import attach_permissions
from ignite.app.repositories.channel import SqlChannelRepository
from ignite.app.repositories.reply import SqlReplyRepository
from ignite.app.repositories.thread import SqlThreadRepository
from ignite.app.services.channel import ChannelService
from ignite.app.services.reply import ReplyService
from ignite.app.services.thread import ThreadService
from ignite.app.support.hashing import BcryptHasher
from ignite.bootstrap import create_container
from ignite.database.factories.channel import ChannelFactory
from ignite.database.factories.reply import ReplyFactory
from ignite.database.factories.thread import ThreadFactory
from ignite.database.factories.user import UserFactory
from ignite.database.seeders.forums import ForumSeeder
from tests.unit.fakes import (
    RecordingDispatcher,
    build_channel_service,
    build_reply_service,
    build_thread_service,
    build_user,
    build_user_service,
)

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


async def create_user(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> User:
    """Persist a user to own forum records."""
    users = build_user_service(session, dispatcher)
    return await users.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )


def test_forum_exceptions() -> None:
    """Expose forum identifiers and slug conflicts in errors."""
    channel_error = ChannelNotFoundError(7)
    thread_error = ThreadNotFoundError(8)
    reply_error = ReplyNotFoundError(9)
    slug_error = ChannelSlugAlreadyTakenError("general")
    thread_slug_error = ThreadSlugAlreadyTakenError("hello")

    assert channel_error.channel_id == 7
    assert str(channel_error) == "Channel 7 not found."
    assert str(ChannelNotFoundError()) == "Channel not found."
    assert thread_error.thread_id == 8
    assert str(thread_error) == "Thread 8 not found."
    assert reply_error.reply_id == 9
    assert str(reply_error) == "Reply 9 not found."
    assert slug_error.slug == "general"
    assert slug_error.status_code == 422
    assert "general" in str(slug_error)
    assert thread_slug_error.slug == "hello"
    assert thread_slug_error.status_code == 422
    assert "hello" in str(thread_slug_error)


def test_forum_policies() -> None:
    """Allow viewing by anyone and edits only by the owner."""
    owner = build_user(user_id=1)
    other = build_user(user_id=2, email="grace@example.com")
    forum_permissions = [
        f"{resource}:{action}"
        for resource in ("channels", "threads", "replies")
        for action in ("read", "create", "update", "delete")
    ]
    attach_permissions(
        owner,
        roles=["user"],
        permissions=forum_permissions,
    )
    attach_permissions(
        other,
        roles=["user"],
        permissions=forum_permissions,
    )
    channel = Channel(name="General", slug="general", user_id=1)
    thread = Thread(
        channel_id=1,
        user_id=1,
        title="Hi",
        slug="hi",
        body="Body",
    )
    reply = Reply(thread_id=1, user_id=1, body="Reply")

    admin = build_user(user_id=3, email="root@example.com")
    attach_permissions(admin, roles=["admin"], permissions=[])

    assert ChannelPolicy().view(other, channel)
    assert not ChannelPolicy().create(other)
    assert not ChannelPolicy().update(owner, channel)
    assert not ChannelPolicy().update(other, channel)
    assert not ChannelPolicy().delete(owner, channel)
    assert not ChannelPolicy().delete(other, channel)
    assert ChannelPolicy().create(admin)
    assert ChannelPolicy().update(admin, channel)
    assert ChannelPolicy().delete(admin, channel)
    assert ThreadPolicy().view(other, thread)
    assert ThreadPolicy().create(other)
    assert ThreadPolicy().update(owner, owner.id)
    assert not ThreadPolicy().update(other, owner.id)
    assert ThreadPolicy().delete(owner, owner.id)
    assert not ThreadPolicy().delete(other, owner.id)
    assert ReplyPolicy().view(other, reply)
    assert ReplyPolicy().create(other)
    assert ReplyPolicy().update(owner, owner.id)
    assert not ReplyPolicy().update(other, owner.id)
    assert ReplyPolicy().delete(owner, owner.id)
    assert not ReplyPolicy().delete(other, owner.id)


def test_forum_requests() -> None:
    """Validate channel, thread and reply payloads."""
    channel_request = StoreChannelRequest(
        name="General",
        description="Talk",
    )
    assert channel_request.description == "Talk"
    assert "slug" not in StoreChannelRequest.model_fields
    assert UpdateChannelRequest().name is None
    assert UpdateThreadRequest().title is None
    assert UpdateReplyRequest().body is None
    with pytest.raises(ValidationError):
        StoreChannelRequest.model_validate(
            {"name": "General", "slug": "general"},
        )
    with pytest.raises(ValidationError):
        UpdateChannelRequest.model_validate({"slug": "general"})
    with pytest.raises(ValidationError):
        StoreChannelRequest(name="")
    with pytest.raises(ValidationError):
        StoreThreadRequest(title="", body="Body")
    with pytest.raises(ValidationError):
        StoreThreadRequest.model_validate(
            {"title": "Hi", "body": "Body", "slug": "hi"},
        )
    with pytest.raises(ValidationError):
        UpdateThreadRequest.model_validate({"slug": "hi"})
    with pytest.raises(ValidationError):
        StoreReplyRequest(body="")
    with pytest.raises(ValidationError):
        UpdateReplyRequest.model_validate({"slug": "hi"})


def test_forum_resources() -> None:
    """Serialise forum models without relationship payloads."""
    now = datetime.now(UTC)
    channel = Channel(
        id=1,
        name="General",
        slug="general",
        description="Talk",
        user_id=1,
        created_at=now,
        updated_at=now,
    )
    author = User(
        id=1,
        name="Ada",
        username="ada",
        email="ada@example.com",
        password="hash",  # pragma: allowlist secret
    )
    thread = Thread(
        id=2,
        channel_id=1,
        user_id=1,
        title="Hello",
        slug="hello",
        body="Opening post",
        created_at=now,
        updated_at=now,
        user=author,
        channel=channel,
    )
    reply = Reply(
        id=3,
        thread_id=2,
        user_id=1,
        body="First reply",
        created_at=now,
        updated_at=now,
        user=author,
    )

    channels = ChannelsResource(
        data=[ChannelResource.model_validate(channel)],
    )
    threads = ThreadsResource(
        data=[ThreadResource.model_validate(thread)],
    )
    replies = RepliesResource(data=[ReplyResource.model_validate(reply)])

    assert channels.data[0].slug == "general"
    assert threads.data[0].title == "Hello"
    assert threads.data[0].slug == "hello"
    assert replies.data[0].body == "First reply"
    assert threads.data[0].author.name == "Ada"
    assert replies.data[0].author.id == 1


async def test_channel_service_crud(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Create, list, update and delete channels with generated slugs."""
    user = await create_user(session, dispatcher)
    service = build_channel_service(session)
    channels = SqlChannelRepository(session)

    assert list(await service.list()) == []
    with pytest.raises(ChannelNotFoundError):
        await service.first()

    channel = await service.create(
        name="General",
        description="Talk",
        user_id=user.id,
    )
    duplicate = await service.create(name="General", user_id=user.id)
    symbols = await service.create(
        name="Café & Tea!",
        user_id=user.id,
    )
    fallback = await service.create(name="!!!", user_id=user.id)

    assert channel.slug == "general"
    assert duplicate.slug == "general-2"
    assert symbols.slug == "cafe-tea"
    assert fallback.slug == "channel"
    assert await service.get(channel.id) is channel
    assert await service.first() is channel
    assert len(await service.list()) == 4
    assert await channels.find_by_slug("general") is channel
    assert await channels.slug_exists("general")
    assert not await channels.slug_exists("missing")

    kept = await service.update(duplicate.id, name="General")
    assert kept.slug == "general-2"

    updated = await service.update(
        channel.id,
        name="Announcements",
        description="News",
    )
    assert updated.name == "Announcements"
    assert updated.slug == "announcements"
    assert updated.description == "News"

    unchanged = await service.update(channel.id, name="Announcements")
    assert unchanged.slug == "announcements"

    collided = await service.update(symbols.id, name="Announcements")
    assert collided.slug == "announcements-2"

    with pytest.raises(ChannelNotFoundError):
        await service.get(999)
    with pytest.raises(ChannelNotFoundError):
        await service.update(999, name="Nobody")
    with pytest.raises(ChannelNotFoundError):
        await service.delete(999)

    await service.delete(channel.id)
    assert await channels.find(channel.id) is None


async def test_channel_service_maps_slug_race(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Report a lost check-then-insert slug race as a conflict."""
    user = await create_user(session, dispatcher)
    service = build_channel_service(session)
    await service.create(name="General", user_id=user.id)

    async def slug_missing(slug: str) -> bool:
        return False

    monkeypatch.setattr(service.channels, "slug_exists", slug_missing)

    with pytest.raises(ChannelSlugAlreadyTakenError):
        await service.create(name="General", user_id=user.id)


async def test_support_channel_cannot_be_deleted(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Keep the reserved support channel, because support threads rely on it."""
    user = await create_user(session, dispatcher)
    service = build_channel_service(session)
    support = await service.create(name="Support", user_id=user.id)

    with pytest.raises(ReservedChannelError):
        await service.delete(support.id)

    assert await service.get(support.id) is support


async def test_thread_service_crud(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Create, list, update and delete threads with generated slugs."""
    user = await create_user(session, dispatcher)
    channel = await build_channel_service(session).create(
        name="General",
        user_id=user.id,
    )
    service = build_thread_service(session)
    threads = SqlThreadRepository(session)

    assert list(await service.list(channel.id, user.id)) == []
    with pytest.raises(ThreadNotFoundError):
        await service.first()
    with pytest.raises(ChannelNotFoundError):
        await service.list(999, user.id)
    with pytest.raises(ChannelNotFoundError):
        await service.create(
            channel_id=999,
            user_id=user.id,
            title="Nowhere",
            body="Opening post",
        )

    thread = await service.create(
        channel_id=channel.id,
        user_id=user.id,
        title="Hello World",
        body="Opening post",
    )
    duplicate = await service.create(
        channel_id=channel.id,
        user_id=user.id,
        title="Hello World",
        body="Another post",
    )
    fallback = await service.create(
        channel_id=channel.id,
        user_id=user.id,
        title="???",
        body="Odd title",
    )

    assert thread.slug == "hello-world"
    assert duplicate.slug == "hello-world-2"
    assert fallback.slug == "thread"
    assert await service.get(thread.id, user.id) is thread
    assert await service.first() is thread
    listed = await service.list(channel.id, user.id)
    assert {item.id for item in listed} == {
        thread.id,
        duplicate.id,
        fallback.id,
    }
    assert await threads.find_by_slug("hello-world") is thread
    assert await threads.slug_exists("hello-world")
    assert not await threads.slug_exists("missing")
    assert await threads.find_by_slug("missing") is None

    updated = await service.update(
        thread.id,
        title="Updated Title",
        body="Edited",
    )
    assert updated.title == "Updated Title"
    assert updated.slug == "updated-title"
    assert updated.body == "Edited"

    unchanged = await service.update(thread.id, title="Updated Title")
    assert unchanged.slug == "updated-title"

    collided = await service.update(
        duplicate.id,
        title="Updated Title",
    )
    assert collided.slug == "updated-title-2"

    with pytest.raises(ThreadNotFoundError):
        await service.get(999, user.id)
    with pytest.raises(ThreadNotFoundError):
        await service.update(999, title="Nobody")
    with pytest.raises(ThreadNotFoundError):
        await service.delete(999)

    await service.delete(thread.id)
    assert await threads.find(thread.id) is None


async def test_thread_service_maps_slug_race(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Report a lost thread slug race as a conflict."""
    user = await create_user(session, dispatcher)
    channel = await build_channel_service(session).create(
        name="General",
        user_id=user.id,
    )
    service = build_thread_service(session)
    await service.create(
        channel_id=channel.id,
        user_id=user.id,
        title="Hello",
        body="Opening post",
    )

    async def slug_missing(slug: str) -> bool:
        return False

    monkeypatch.setattr(service.threads, "slug_exists", slug_missing)

    with pytest.raises(ThreadSlugAlreadyTakenError):
        await service.create(
            channel_id=channel.id,
            user_id=user.id,
            title="Hello",
            body="Another post",
        )


async def test_reply_service_crud(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Create, list, update and delete replies."""
    user = await create_user(session, dispatcher)
    channel = await build_channel_service(session).create(
        name="General",
        user_id=user.id,
    )
    thread = await build_thread_service(session).create(
        channel_id=channel.id,
        user_id=user.id,
        title="Hello",
        body="Opening post",
    )
    service = build_reply_service(session)
    replies = SqlReplyRepository(session)

    assert list(await service.list(thread.id, user.id)) == []
    with pytest.raises(ReplyNotFoundError):
        await service.first()
    with pytest.raises(ThreadNotFoundError):
        await service.list(999, user.id)
    with pytest.raises(ThreadNotFoundError):
        await service.create(thread_id=999, user_id=user.id, body="Nowhere")

    first = await service.create(
        thread_id=thread.id,
        user_id=user.id,
        body="First",
    )
    second = await service.create(
        thread_id=thread.id,
        user_id=user.id,
        body="Second",
    )

    assert await service.get(first.id, user.id) is first
    assert await service.first() is first
    listed = await service.list(thread.id, user.id)
    assert [item.id for item in listed] == [first.id, second.id]
    assert len(await replies.all()) == 2

    updated = await service.update(first.id, body="Edited")
    assert updated.body == "Edited"
    unchanged = await service.update(first.id)
    assert unchanged.body == "Edited"

    with pytest.raises(ReplyNotFoundError):
        await service.get(999, user.id)
    with pytest.raises(ReplyNotFoundError):
        await service.update(999, body="Nobody")
    with pytest.raises(ReplyNotFoundError):
        await service.delete(999)

    await service.delete(first.id)
    assert await replies.find(first.id) is None


async def test_channel_actions(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Create, update and delete channels through actions."""
    user = await create_user(session, dispatcher)
    service = build_channel_service(session)
    channels = SqlChannelRepository(session)
    create = CreateChannelAction(service)
    update = UpdateChannelAction(service)
    delete = DeleteChannelAction(service)

    channel = await create.execute(
        name="General",
        user_id=user.id,
    )
    other = await create.execute(
        name="Random",
        user_id=user.id,
    )

    assert channel.id is not None
    assert channel.slug == "general"
    assert await channels.find_by_slug("general") is channel

    updated = await update.execute(
        channel.id,
        name="Announcements",
        description="News",
    )

    assert updated.name == "Announcements"
    assert updated.slug == "announcements"
    assert updated.description == "News"

    await delete.execute(channel.id)
    assert await channels.find(channel.id) is None
    assert await channels.find(other.id) is other


async def test_thread_actions(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Create, update and delete threads through actions."""
    user = await create_user(session, dispatcher)
    channel = await build_channel_service(session).create(
        name="General",
        user_id=user.id,
    )
    service = build_thread_service(session)
    threads = SqlThreadRepository(session)
    create = CreateThreadAction(service)
    update = UpdateThreadAction(service)
    delete = DeleteThreadAction(service)

    thread = await create.execute(
        channel_id=channel.id,
        user_id=user.id,
        title="Hello",
        body="Opening post",
    )

    assert thread.slug == "hello"
    updated = await update.execute(thread.id, title="Updated")
    assert updated.title == "Updated"
    assert updated.slug == "updated"

    await delete.execute(thread.id)
    assert await threads.find(thread.id) is None


async def test_reply_actions(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Create, update and delete replies through actions."""
    user = await create_user(session, dispatcher)
    channel = await build_channel_service(session).create(
        name="General",
        user_id=user.id,
    )
    thread = await build_thread_service(session).create(
        channel_id=channel.id,
        user_id=user.id,
        title="Hello",
        body="Opening post",
    )
    service = build_reply_service(session)
    replies = SqlReplyRepository(session)
    create = CreateReplyAction(service)
    update = UpdateReplyAction(service)
    delete = DeleteReplyAction(service)

    reply = await create.execute(
        thread_id=thread.id,
        user_id=user.id,
        body="First",
    )

    updated = await update.execute(reply.id, body="Edited")
    assert updated.body == "Edited"

    await delete.execute(reply.id)
    assert await replies.find(reply.id) is None


async def test_forum_factories_and_seeder(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Build forum records and seed a complete thread."""
    user = await create_user(session, dispatcher)
    channels = ChannelFactory(session)
    threads = ThreadFactory(session)
    replies = ReplyFactory(session)

    channel = channels.make(user_id=user.id)
    assert channel.name
    assert channel.slug

    channel = await channels.create(user_id=user.id)
    thread = await threads.create(
        channel_id=channel.id,
        user_id=user.id,
    )
    reply = await replies.create(thread_id=thread.id, user_id=user.id)

    assert thread.channel_id == channel.id
    assert thread.slug
    assert reply.thread_id == thread.id

    seeder = ForumSeeder(
        UserFactory(session, BcryptHasher()),
        channels,
        threads,
        replies,
    )
    await seeder.run()

    seeded_threads = await SqlThreadRepository(session).all()
    seeded_replies = await SqlReplyRepository(session).for_thread(thread.id)
    assert len(seeded_threads) == 2
    assert [item.id for item in seeded_replies] == [reply.id]


async def test_container_resolves_forum_contracts() -> None:
    """Resolve forum repositories, managers and the forum seeder."""
    container = create_container()
    try:
        async with container() as request_container:
            assert isinstance(
                await request_container.get(ChannelRepository),
                SqlChannelRepository,
            )
            assert isinstance(
                await request_container.get(ThreadRepository),
                SqlThreadRepository,
            )
            assert isinstance(
                await request_container.get(ReplyRepository),
                SqlReplyRepository,
            )
            assert isinstance(
                await request_container.get(ChannelManager),
                ChannelService,
            )
            assert isinstance(
                await request_container.get(ThreadManager),
                ThreadService,
            )
            assert isinstance(
                await request_container.get(ReplyManager),
                ReplyService,
            )
            assert isinstance(
                await request_container.get(ForumSeeder),
                ForumSeeder,
            )
    finally:
        await container.close()


async def test_channel_service_dispatches_events(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Dispatch created, updated and deleted events for channels."""
    user = await create_user(session, dispatcher)
    service = build_channel_service(session, dispatcher)
    dispatcher.events.clear()

    channel = await service.create(
        name="General",
        description="Talk",
        user_id=user.id,
    )
    await service.update(channel.id, name="Announcements")
    await service.delete(channel.id)

    created, updated, deleted = dispatcher.events
    assert isinstance(created, ChannelCreated)
    assert created.channel_id == channel.id
    assert created.slug == "general"
    assert created.user_id == user.id
    assert isinstance(updated, ChannelUpdated)
    assert updated.slug == "announcements"
    assert isinstance(deleted, ChannelDeleted)
    assert deleted.channel_id == channel.id


async def test_thread_service_dispatches_events(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Dispatch created, updated and deleted events for threads."""
    user = await create_user(session, dispatcher)
    channel = await build_channel_service(session).create(
        name="General",
        user_id=user.id,
    )
    service = build_thread_service(session, dispatcher)
    dispatcher.events.clear()

    thread = await service.create(
        channel_id=channel.id,
        user_id=user.id,
        title="Hello",
        body="Opening post",
    )
    await service.update(thread.id, title="Updated")
    await service.delete(thread.id)

    created, updated, deleted = dispatcher.events
    assert isinstance(created, ThreadCreated)
    assert created.thread_id == thread.id
    assert created.channel_id == channel.id
    assert created.slug == "hello"
    assert isinstance(updated, ThreadUpdated)
    assert updated.slug == "updated"
    assert isinstance(deleted, ThreadDeleted)
    assert deleted.thread_id == thread.id


async def test_reply_service_dispatches_events(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Dispatch created, updated and deleted events for replies."""
    user = await create_user(session, dispatcher)
    channel = await build_channel_service(session).create(
        name="General",
        user_id=user.id,
    )
    thread = await build_thread_service(session).create(
        channel_id=channel.id,
        user_id=user.id,
        title="Hello",
        body="Opening post",
    )
    service = build_reply_service(session, dispatcher)
    dispatcher.events.clear()

    reply = await service.create(
        thread_id=thread.id,
        user_id=user.id,
        body="First",
    )
    await service.update(reply.id, body="Edited")
    await service.delete(reply.id)

    created, updated, deleted = dispatcher.events
    assert isinstance(created, ReplyCreated)
    assert created.reply_id == reply.id
    assert created.thread_id == thread.id
    assert created.user_id == user.id
    assert isinstance(updated, ReplyUpdated)
    assert isinstance(deleted, ReplyDeleted)
    assert deleted.reply_id == reply.id
