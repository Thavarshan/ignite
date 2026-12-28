"""Tests for database factories and seeders."""

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ignite.app.enums.permission_action import PermissionAction
from ignite.app.enums.ticket_status import TicketStatus
from ignite.app.models.channel import Channel
from ignite.app.models.knowledge_base import KnowledgeBase
from ignite.app.models.knowledge_document import KnowledgeDocument
from ignite.app.models.knowledge_source import KnowledgeSource
from ignite.app.models.permission import Permission
from ignite.app.models.reply import Reply
from ignite.app.models.role import Role
from ignite.app.models.thread import Thread
from ignite.app.models.ticket import Ticket
from ignite.app.models.ticket_message import TicketMessage
from ignite.app.models.ticket_status_history import TicketStatusHistory
from ignite.app.models.user import User
from ignite.app.models.user_activity import UserActivityRecord
from ignite.app.models.workflow_run import WorkflowRunRecord
from ignite.app.support.hashing import BcryptHasher, verify_password
from ignite.app.support.permission_catalog import permission_description_for
from ignite.app.support.repository import Config
from ignite.database.factories.channel import ChannelFactory
from ignite.database.factories.permission import PermissionFactory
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
    assert verify_password("password123", user.password)


async def test_permission_factory_uses_the_permission_catalog(
    session: AsyncSession,
) -> None:
    """Build consistent permission names, resources, and valid actions."""
    permission = PermissionFactory(session).make()

    assert isinstance(permission, Permission)
    assert permission.action in {action.value for action in PermissionAction}
    assert permission.name == (
        f"{permission.resource.value}:{permission.action}"
    )
    assert permission.description == permission_description_for(
        permission.resource,
        PermissionAction(permission.action),
    )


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


async def build_demo_data_seeder(session: AsyncSession) -> DemoDataSeeder:
    """Build the demo seeder with the same catalog used by the app."""
    hasher = BcryptHasher()
    admin = User(
        name="Admin",
        username="admin",
        email="admin@example.com",
        password=hasher.hash(DEMO_PASSWORD),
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
    return DemoDataSeeder(
        session,
        hasher,
        Config(
            {
                "app": {"env": "local"},
                "auth": {"admin": {"email": "admin@example.com"}},
                "models": {
                    "default": "gpt-4o-mini",
                    "catalog": [
                        {
                            "id": "gpt-4o-mini",
                            "name": "GPT-4o mini",
                            "provider": "openai",
                        },
                    ],
                },
            },
        ),
    )


async def test_demo_data_seeder_is_comprehensive_and_idempotent(
    session: AsyncSession,
) -> None:
    """Seed working accounts and varied app data once, even when rerun."""
    seeder = await build_demo_data_seeder(session)

    await seeder.run()
    await seeder.run()

    users = (await session.scalars(select(User))).all()
    channels = (await session.scalars(select(Channel))).all()
    threads = (await session.scalars(select(Thread))).all()
    replies = (await session.scalars(select(Reply))).all()
    activities = (await session.scalars(select(UserActivityRecord))).all()
    workflows = (await session.scalars(select(WorkflowRunRecord))).all()
    tickets = (
        await session.scalars(
            select(Ticket).where(Ticket.source == "demo"),
        )
    ).all()
    ticket_messages = (await session.scalars(select(TicketMessage))).all()
    ticket_history = (await session.scalars(select(TicketStatusHistory))).all()
    base = await session.get(KnowledgeBase, 1)
    sources = (await session.scalars(select(KnowledgeSource))).all()
    documents = (await session.scalars(select(KnowledgeDocument))).all()

    assert len(users) == 5
    assert len(channels) == 3
    assert len(threads) == 6
    assert len(replies) == 5
    assert len(activities) == 21
    assert len(workflows) == 3
    assert len(tickets) == 5
    assert len(ticket_messages) == 13
    assert len(ticket_history) == 11
    assert base is not None
    assert base.name == "Ignite Support Library"
    assert len(sources) == 6
    assert len(documents) == 4
    assert {ticket.status for ticket in tickets} == {
        status.value for status in TicketStatus
    }
    assert any(message.is_internal for message in ticket_messages)
    assert any(
        source.source_type == "url" and source.status == "pending"
        for source in sources
    )
    assert any(
        source.status == "failed" and source.ingestion_error
        for source in sources
    )
    assert all(document.content for document in documents)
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
    admin = next(user for user in users if user.email == "admin@example.com")
    assert {role.slug for role in admin.roles} == {"admin"}
    assert {run.status for run in workflows} == {"completed", "failed"}
    assert {(run.model, run.provider) for run in workflows} == {
        ("gpt-4o-mini", "openai"),
    }
    assert all(run.finished_at is not None for run in workflows)
    assert all(run.attempt_count == 1 for run in workflows)
    assert all(
        entry.details is None
        or not {"email", "password", "reply", "token"} & entry.details.keys()
        for entry in activities
    )


async def test_demo_data_seeder_reconciles_fixture_owned_fields(
    session: AsyncSession,
) -> None:
    """Restore stable demo profiles, role grants, content, and model identity.

    Fixture-owned demo data converges to its declared values on every run.
    """
    seeder = await build_demo_data_seeder(session)
    await seeder.run()
    customer = await session.scalar(
        select(User).where(User.email == "customer@ignite.test"),
    )
    assert customer is not None
    customer.name = "Wrong name"
    customer.username = "wrong-username"
    customer.invitation_pending = True
    agent_role = await session.scalar(select(Role).where(Role.slug == "agent"))
    assert agent_role is not None
    customer.roles.append(agent_role)
    channel = await session.scalar(
        select(Channel).where(Channel.slug == "demo-product-support"),
    )
    assert channel is not None
    channel.name = "Wrong channel"
    thread = await session.scalar(
        select(Thread).where(Thread.slug == "demo-account-setup"),
    )
    assert thread is not None
    thread.body = "Wrong opening message"
    run = await session.scalar(
        select(WorkflowRunRecord).where(
            WorkflowRunRecord.idempotency_key == "demo:customer:completed",
        ),
    )
    assert run is not None
    run.model = "demo-model"
    run.provider = "unknown"

    await seeder.run()

    assert customer.name == "Morgan Lee"
    assert customer.username == "morgan-lee"
    assert customer.invitation_pending is False
    assert {role.slug for role in customer.roles} == {"user"}
    assert channel.name == "Product Support"
    assert thread.body == (
        "I accepted my invitation and would like to update my profile."
    )
    assert (run.model, run.provider) == ("gpt-4o-mini", "openai")
    assert run.finished_at is not None
    assert run.attempt_count == 1


async def test_demo_data_seeder_reconciles_ticket_and_knowledge_fixtures(
    session: AsyncSession,
) -> None:
    """Restore demo ticket conversations and versioned knowledge documents."""
    seeder = await build_demo_data_seeder(session)
    await seeder.run()
    ticket = await session.scalar(
        select(Ticket).where(
            Ticket.source == "demo",
            Ticket.category == "account-access",
        ),
    )
    assert ticket is not None
    ticket.title = "Wrong ticket title"
    ticket.status = "closed"
    base = await session.get(KnowledgeBase, 1)
    assert base is not None
    base.name = "Wrong library"
    source = await session.scalar(
        select(KnowledgeSource).where(
            KnowledgeSource.name == "Account access and password reset",
        ),
    )
    assert source is not None
    source.name = "Wrong source name"
    source.documents[0].content = "Wrong document content"

    await seeder.run()

    assert ticket.title == "Password reset link expired"
    assert ticket.status == TicketStatus.OPEN.value
    assert len(ticket.conversation.messages) == 4
    assert any(message.is_internal for message in ticket.conversation.messages)
    assert base.name == "Ignite Support Library"
    assert source.name == "Account access and password reset"
    assert len(source.documents) == 1
    content = source.documents[0].content
    assert content is not None
    assert "# Account access" in content
