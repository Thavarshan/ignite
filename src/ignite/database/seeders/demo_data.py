"""Seed a complete, repeatable local demo dataset.

This module creates stable accounts and representative application records.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: TC002 — Dishka resolves it.
from sqlalchemy.orm import selectinload

from ignite.app.contracts.hasher import Hasher  # noqa: TC001 — Dishka resolves it.
from ignite.app.enums.workflow_run_status import WorkflowRunStatus
from ignite.app.models.channel import Channel
from ignite.app.models.reply import Reply
from ignite.app.models.role import Role
from ignite.app.models.thread import Thread
from ignite.app.models.user import User
from ignite.app.models.user_activity import UserActivityRecord
from ignite.app.models.workflow_run import WorkflowRunRecord
from ignite.app.support.repository import Config  # noqa: TC001 — Dishka resolves it.
from ignite.database.seeders.seeder import Seeder

DEMO_PASSWORD = "password123"  # noqa: S105 — local-only demo credentials.


@dataclass(frozen=True)
class _Persona:
    """A stable demo account and its default role.

    Attributes:
        key: Stable key used in fixture relationships.
        name: Display name.
        username: Login username.
        email: Login email address.
        role: Built-in role slug.
        invitation_pending: Whether password setup is pending.
    """

    key: str
    name: str
    username: str
    email: str
    role: str
    invitation_pending: bool = False


@dataclass(frozen=True)
class _Channel:
    """A stable demo channel.

    Attributes:
        slug: Stable channel identifier.
        name: Display name.
        description: Channel summary.
    """

    slug: str
    name: str
    description: str


@dataclass(frozen=True)
class _Reply:
    """A stable reply in a demo thread.

    Attributes:
        author: Key of the reply author.
        body: Demonstration reply content.
    """

    author: str
    body: str


@dataclass(frozen=True)
class _Thread:
    """A stable demo thread with optional assignment and replies.

    Attributes:
        slug: Stable thread identifier.
        channel: Channel slug.
        author: Key of the thread author.
        title: Discussion title.
        body: Opening message.
        assigned_to: Key of the assigned agent, when assigned.
        replies: Seed replies.
    """

    slug: str
    channel: str
    author: str
    title: str
    body: str
    assigned_to: str | None
    replies: tuple[_Reply, ...] = ()


PERSONAS = (
    _Persona(
        "agent",
        "Riley Chen",
        "riley-chen",
        "agent@ignite.test",
        "agent",
    ),
    _Persona(
        "customer",
        "Morgan Lee",
        "morgan-lee",
        "customer@ignite.test",
        "user",
    ),
    _Persona(
        "contributor",
        "Sam Taylor",
        "sam-taylor",
        "contributor@ignite.test",
        "user",
    ),
    _Persona(
        "invited",
        "Alex Jordan",
        "alex-jordan",
        "invited@ignite.test",
        "user",
        invitation_pending=True,
    ),
)

CHANNELS = (
    _Channel(
        "demo-getting-started",
        "Getting Started",
        "Questions and tips for getting started with Ignite.",
    ),
    _Channel(
        "demo-product-support",
        "Product Support",
        "Troubleshooting and product support discussions.",
    ),
    _Channel(
        "demo-announcements",
        "Announcements",
        "Product news and community announcements.",
    ),
)

THREADS = (
    _Thread(
        "demo-account-setup",
        "demo-getting-started",
        "customer",
        "How do I finish setting up my account?",
        "I accepted my invitation and would like to update my profile.",
        "agent",
        (
            _Reply(
                "agent",
                "Open your profile menu and choose Account settings.",
            ),
            _Reply(
                "customer",
                "Thanks, I found the settings and updated my profile.",
            ),
        ),
    ),
    _Thread(
        "demo-api-keys",
        "demo-product-support",
        "contributor",
        "Where can I manage API access?",
        "I am exploring the API and need to understand authentication.",
        "agent",
        (
            _Reply(
                "agent",
                "The API guide covers token setup and authenticated routes.",
            ),
        ),
    ),
    _Thread(
        "demo-notifications",
        "demo-product-support",
        "customer",
        "Can I change notification preferences?",
        "I would like to receive fewer email notifications.",
        None,
    ),
    _Thread(
        "demo-feature-request",
        "demo-getting-started",
        "contributor",
        "A suggestion for the discussion view",
        "A compact view would help when reviewing long conversations.",
        None,
        (
            _Reply(
                "customer",
                "I would use this too, especially on smaller screens.",
            ),
        ),
    ),
    _Thread(
        "demo-release-notes",
        "demo-announcements",
        "agent",
        "Welcome to the Ignite demo workspace",
        "This seeded workspace includes accounts, discussions, and activity.",
        None,
    ),
    _Thread(
        "demo-invitation-help",
        "demo-getting-started",
        "invited",
        "I need help accepting my invitation",
        "I received an invitation and would like to know what happens next.",
        "agent",
        (
            _Reply(
                "agent",
                "Use the invitation link to choose a password and activate it.",
            ),
        ),
    ),
)


class DemoDataSeeder(Seeder):
    """Populate local development with realistic application records.

    The stable account identifiers and natural keys make this seeder safe to
    rerun. It does not manufacture queue jobs or outbox events; the normal
    RBAC event listeners may still enqueue their own notifications.

    Attributes:
        session: Request-scoped database session.
        hasher: Password hasher for demo accounts.
        config: Application configuration used to locate the admin account.
    """

    def __init__(
        self,
        session: AsyncSession,
        hasher: Hasher,
        config: Config,
    ) -> None:
        """Store the session, password hasher, and configuration.

        Args:
            session: Request-scoped database session.
            hasher: Password hasher for demo accounts.
            config: Application configuration.
        """
        self.session = session
        self.hasher = hasher
        self.config = config

    async def run(self) -> None:
        """Seed accounts, forum content, activity, and AI run history.

        Built-in roles and the configured administrator must already exist.
        """
        admin_email = self.config.require_str("auth.admin.email")
        admin = await self._user_by_email(admin_email)
        if admin is None:
            message = "Run the RBAC seeder before the demo data seeder."
            raise RuntimeError(message)

        personas = {
            persona.key: await self._persona(persona) for persona in PERSONAS
        }
        personas["admin"] = admin
        roles = await self._roles()
        for persona in PERSONAS:
            self._assign_role(personas[persona.key], roles[persona.role])

        channels = await self._channels(admin)
        threads = await self._threads(personas, channels)
        await self._activity(personas, threads)
        await self._workflow_runs(personas)
        await self.session.flush()

    async def _persona(self, persona: _Persona) -> User:
        """Find or create one stable demo account."""
        user = await self._user_by_email(persona.email)
        if user is None:
            user = User(
                name=persona.name,
                username=persona.username,
                email=persona.email,
                password=self.hasher.hash(DEMO_PASSWORD),
                invitation_pending=persona.invitation_pending,
                roles=[],
            )
            self.session.add(user)
            await self.session.flush()
        elif persona.invitation_pending:
            user.invitation_pending = True
        return user

    async def _user_by_email(self, email: str) -> User | None:
        """Find a user while loading roles for idempotent assignment."""
        result = await self.session.scalars(
            select(User)
            .options(selectinload(User.roles))
            .where(User.email == email),
        )
        return result.one_or_none()

    async def _roles(self) -> dict[str, Role]:
        """Load the built-in roles needed by the demo accounts."""
        result = await self.session.scalars(
            select(Role).where(Role.slug.in_(("admin", "agent", "user"))),
        )
        roles = {role.slug: role for role in result.all()}
        if set(roles) != {"admin", "agent", "user"}:
            message = "Run the RBAC seeder before the demo data seeder."
            raise RuntimeError(message)
        return roles

    @staticmethod
    def _assign_role(user: User, role: Role) -> None:
        """Assign a role only when the user does not already have it."""
        if role not in user.roles:
            user.roles.append(role)

    async def _channels(self, admin: User) -> dict[str, Channel]:
        """Find or create the sample channels."""
        channels: dict[str, Channel] = {}
        for fixture in CHANNELS:
            result = await self.session.scalars(
                select(Channel).where(Channel.slug == fixture.slug),
            )
            channel = result.one_or_none()
            if channel is None:
                channel = Channel(
                    name=fixture.name,
                    slug=fixture.slug,
                    description=fixture.description,
                    user_id=admin.id,
                )
                self.session.add(channel)
                await self.session.flush()
            channels[fixture.slug] = channel
        return channels

    async def _threads(
        self,
        personas: dict[str, User],
        channels: dict[str, Channel],
    ) -> dict[str, Thread]:
        """Find or create sample threads and their distinct replies."""
        threads: dict[str, Thread] = {}
        for fixture in THREADS:
            result = await self.session.scalars(
                select(Thread).where(Thread.slug == fixture.slug),
            )
            thread = result.one_or_none()
            if thread is None:
                thread = Thread(
                    channel_id=channels[fixture.channel].id,
                    user_id=personas[fixture.author].id,
                    title=fixture.title,
                    slug=fixture.slug,
                    body=fixture.body,
                    assigned_to_id=(
                        personas[fixture.assigned_to].id
                        if fixture.assigned_to is not None
                        else None
                    ),
                )
                self.session.add(thread)
                await self.session.flush()
            threads[fixture.slug] = thread
            await self._replies(thread, fixture.replies, personas)
        return threads

    async def _replies(
        self,
        thread: Thread,
        fixtures: tuple[_Reply, ...],
        personas: dict[str, User],
    ) -> None:
        """Create replies identified by their seeded author and body."""
        for fixture in fixtures:
            result = await self.session.scalars(
                select(Reply).where(
                    Reply.thread_id == thread.id,
                    Reply.user_id == personas[fixture.author].id,
                    Reply.body == fixture.body,
                ),
            )
            if result.first() is None:
                self.session.add(
                    Reply(
                        thread_id=thread.id,
                        user_id=personas[fixture.author].id,
                        body=fixture.body,
                    ),
                )

    async def _activity(
        self,
        personas: dict[str, User],
        threads: dict[str, Thread],
    ) -> None:
        """Create safe, stable activity records spanning several dates."""
        now = datetime.now(UTC)
        events: list[tuple[str, str, str, int, dict[str, str] | None]] = [
            ("admin", "admin", "account.registered", 30, None),
            ("admin", "admin", "auth.login", 1, None),
            ("agent", "agent", "account.registered", 14, None),
            ("agent", "admin", "access.role_assigned", 13, None),
            ("agent", "agent", "auth.login", 1, None),
            ("customer", "customer", "account.registered", 12, None),
            ("customer", "admin", "access.role_assigned", 11, None),
            (
                "customer",
                "customer",
                "content.thread_created",
                9,
                {"title": threads["demo-account-setup"].title},
            ),
            ("customer", "agent", "content.reply_created", 8, None),
            (
                "customer",
                "customer",
                "security.password_changed",
                7,
                {"method": "password_reset"},
            ),
            ("customer", "customer", "auth.logout", 6, None),
            ("customer", "customer", "auth.login", 5, None),
            ("customer", "customer", "auth.login", 4, None),
            ("customer", "customer", "auth.login", 3, None),
            ("customer", "customer", "auth.login", 2, None),
            ("customer", "customer", "auth.login", 1, None),
            ("customer", "customer", "auth.login", 0, None),
            ("contributor", "contributor", "account.registered", 6, None),
            ("contributor", "admin", "access.role_assigned", 5, None),
            ("invited", "admin", "account.invited", 2, None),
            ("invited", "admin", "access.role_assigned", 2, None),
        ]

        for number, (
            user_key,
            actor_key,
            action,
            days_ago,
            details,
        ) in enumerate(events):
            event_id = uuid5(
                NAMESPACE_URL,
                f"ignite-demo-activity-{user_key}-{number}",
            )
            exists = await self.session.scalar(
                select(UserActivityRecord.id).where(
                    UserActivityRecord.event_id == event_id,
                ),
            )
            if exists is not None:
                continue
            self.session.add(
                UserActivityRecord(
                    event_id=event_id,
                    user_id=personas[user_key].id,
                    actor_user_id=personas[actor_key].id,
                    action=action,
                    details=details,
                    occurred_at=now - timedelta(days=days_ago),
                ),
            )

    async def _workflow_runs(
        self,
        personas: dict[str, User],
    ) -> None:
        """Create finished AI runs without dispatching work to a worker."""
        fixtures = (
            (
                "customer",
                "demo:customer:completed",
                WorkflowRunStatus.COMPLETED,
                "Summarize the account setup discussion.",
                (
                    "The customer completed profile setup after following "
                    "the agent's instructions."
                ),
                None,
                184,
                42,
            ),
            (
                "customer",
                "demo:customer:failed",
                WorkflowRunStatus.FAILED,
                "Classify this sample support request.",
                None,
                "Provider unavailable in the demo fixture.",
                77,
                0,
            ),
            (
                "agent",
                "demo:agent:completed",
                WorkflowRunStatus.COMPLETED,
                "Draft a concise reply about API authentication.",
                (
                    "You can authenticate with a bearer token. See the API "
                    "guide for setup steps."
                ),
                None,
                121,
                31,
            ),
        )
        for (
            user_key,
            idempotency_key,
            status,
            prompt,
            response,
            error,
            input_tokens,
            output_tokens,
        ) in fixtures:
            existing = await self.session.scalar(
                select(WorkflowRunRecord.id).where(
                    WorkflowRunRecord.user_id == personas[user_key].id,
                    WorkflowRunRecord.idempotency_key == idempotency_key,
                ),
            )
            if existing is None:
                self.session.add(
                    WorkflowRunRecord(
                        user_id=personas[user_key].id,
                        status=status,
                        model="demo-model",
                        prompt=prompt,
                        response=response,
                        error=error,
                        idempotency_key=idempotency_key,
                        input_tokens=input_tokens,
                        output_tokens=output_tokens,
                    ),
                )
