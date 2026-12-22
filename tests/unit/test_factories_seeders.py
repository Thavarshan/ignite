"""Tests for database factories and seeders."""

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ignite.app.models.channel import Channel
from ignite.app.models.reply import Reply
from ignite.app.models.role import Role
from ignite.app.models.thread import Thread
from ignite.app.models.user import User
from ignite.app.models.user_activity import UserActivityRecord
from ignite.app.models.workflow_run import WorkflowRunRecord
from ignite.app.support.hashing import BcryptHasher, verify_password
from ignite.app.support.repository import Config
from ignite.database.factories.channel import ChannelFactory
from ignite.database.factories.reply import ReplyFactory
from ignite.database.factories.thread import ThreadFactory
from ignite.database.factories.user import UserFactory
from ignite.database.seeders.database_seeder import DatabaseSeeder
from ignite.database.seeders.demo_data import DEMO_PASSWORD, DemoDataSeeder
from ignite.database.seeders.forums import ForumSeeder
from ignite.database.seeders.seeder import Seeder
from ignite.database.seeders.users import UserSeeder


async def count_users(session: AsyncSession) -> int:
    """Count users in the database."""
    result = await session.scalars(select(User))
    return len(result.all())


def build_forum_seeder(session: AsyncSession) -> ForumSeeder:
    """Build a forum seeder backed by the test session."""
    return ForumSeeder(
        UserFactory(session, BcryptHasher()),
        ChannelFactory(session),
        ThreadFactory(session),
        ReplyFactory(session),
    )


async def test_factory_make_builds_unsaved_user(
    session: AsyncSession,
) -> None:
    """Build an unsaved user with generated attributes."""
    factory = UserFactory(session, BcryptHasher())

    user = factory.make()

    assert user.name
    assert user.email.endswith("@example.com")
    assert verify_password("password", user.password)


async def test_factory_creates_users(session: AsyncSession) -> None:
    """Persist one or many users through the factory."""
    factory = UserFactory(session, BcryptHasher())

    user = await factory.create()
    many = await factory.create_many(2)

    assert user.id is not None
    assert len(many) == 2
    assert await count_users(session) == 3


async def test_user_seeder_creates_users(session: AsyncSession) -> None:
    """Seed ten users through the user seeder."""
    seeder = UserSeeder(UserFactory(session, BcryptHasher()))

    await seeder.run()

    assert await count_users(session) == 10


async def test_database_seeder_runs_default_seeders() -> None:
    """Run RBAC before demo data, only in a local environment."""
    calls: list[str] = []
    seeder = DatabaseSeeder(
        Config({"app": {"env": "local"}}),
        _RecordingSeeder("rbac", calls),
        _RecordingSeeder("demo", calls),
        _RecordingSeeder("load-test", calls),
    )

    await seeder.run()

    assert calls == ["rbac", "demo", "load-test"]


class _RecordingSeeder(Seeder):
    """Record calls while testing default seeder composition."""

    def __init__(self, name: str, calls: list[str]) -> None:
        self.name = name
        self.calls = calls

    async def run(self) -> None:
        self.calls.append(self.name)


async def test_database_seeder_rejects_non_local_environment() -> None:
    """Do not create accounts with shared credentials outside local."""
    calls: list[str] = []
    seeder = DatabaseSeeder(
        Config({"app": {"env": "production"}}),
        _RecordingSeeder("rbac", calls),
        _RecordingSeeder("demo", calls),
        _RecordingSeeder("load-test", calls),
    )

    with pytest.raises(RuntimeError, match="APP_ENV=local"):
        await seeder.run()

    assert calls == []


async def test_demo_data_seeder_is_comprehensive_and_idempotent(
    session: AsyncSession,
) -> None:
    """Seed working accounts and varied app data once, even when rerun."""
    hasher = BcryptHasher()
    admin = User(
        name="Admin",
        username="admin",
        email="admin@example.com",
        password=hasher.hash("admin-password"),
    )
    session.add(admin)
    session.add_all(
        [
            Role(name="Admin", slug="admin"),
            Role(name="Agent", slug="agent"),
            Role(name="User", slug="user"),
        ],
    )
    await session.flush()
    seeder = DemoDataSeeder(
        session,
        hasher,
        Config(
            {
                "app": {"env": "local"},
                "auth": {"admin": {"email": "admin@example.com"}},
            },
        ),
    )

    await seeder.run()
    await seeder.run()

    users = (await session.scalars(select(User))).all()
    channels = (await session.scalars(select(Channel))).all()
    threads = (await session.scalars(select(Thread))).all()
    replies = (await session.scalars(select(Reply))).all()
    activities = (await session.scalars(select(UserActivityRecord))).all()
    workflows = (await session.scalars(select(WorkflowRunRecord))).all()

    assert len(users) == 5
    assert len(channels) == 3
    assert len(threads) == 6
    assert len(replies) == 5
    assert len(activities) == 21
    assert len(workflows) == 3
    customer = next(
        user for user in users if user.email == "customer@ignite.test"
    )
    invited = next(
        user for user in users if user.email == "invited@ignite.test"
    )
    agent = next(user for user in users if user.email == "agent@ignite.test")
    assert sum(item.user_id == customer.id for item in activities) > 10
    assert verify_password(DEMO_PASSWORD, customer.password)
    assert invited.invitation_pending is True
    assert {role.slug for role in customer.roles} == {"user"}
    assert {role.slug for role in agent.roles} == {"agent"}
    assert {run.status for run in workflows} == {"completed", "failed"}
    assert all(
        entry.details is None
        or not {"email", "password", "reply", "token"} & entry.details.keys()
        for entry in activities
    )
