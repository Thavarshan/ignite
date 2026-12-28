"""Seed a complete, repeatable local demo dataset.

This module creates stable accounts and representative product records.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: TC002 — Dishka resolves it.
from sqlalchemy.orm import selectinload

from ignite.app.ai.models.model_catalog import ModelCatalog
from ignite.app.contracts.hasher import Hasher  # noqa: TC001 — Dishka resolves it.
from ignite.app.enums.knowledge_source_status import KnowledgeSourceStatus
from ignite.app.enums.knowledge_source_type import KnowledgeSourceType
from ignite.app.enums.role import Role as RoleSlug
from ignite.app.enums.ticket_priority import TicketPriority
from ignite.app.enums.ticket_status import TicketStatus
from ignite.app.enums.workflow_run_status import WorkflowRunStatus
from ignite.app.models.channel import Channel
from ignite.app.models.knowledge_base import KnowledgeBase
from ignite.app.models.knowledge_document import KnowledgeDocument
from ignite.app.models.knowledge_source import KnowledgeSource
from ignite.app.models.reply import Reply
from ignite.app.models.role import Role
from ignite.app.models.thread import Thread
from ignite.app.models.ticket import Ticket
from ignite.app.models.ticket_conversation import TicketConversation
from ignite.app.models.ticket_message import TicketMessage
from ignite.app.models.ticket_status_history import TicketStatusHistory
from ignite.app.models.user import User
from ignite.app.models.user_activity import UserActivityRecord
from ignite.app.models.workflow_run import WorkflowRunRecord
from ignite.app.support.repository import Config  # noqa: TC001 — Dishka resolves it.
from ignite.database.seeders.seeder import Seeder

DEMO_PASSWORD = "password123"  # noqa: S105  # nosec B105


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
    role: RoleSlug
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


@dataclass(frozen=True)
class _TicketMessageFixture:
    """A seeded public ticket message or private staff note.

    Attributes:
        author: Persona key for the message author.
        body: Message content displayed in the demo ticket.
        is_internal: Whether the message is a private staff note.
        days_ago: Age of the message relative to the seed timestamp.
    """

    author: str
    body: str
    is_internal: bool = False
    days_ago: int = 0


@dataclass(frozen=True)
class _TicketTransitionFixture:
    """One seeded ticket lifecycle transition.

    Attributes:
        actor: Persona key for the user changing the ticket.
        from_status: Previous status, or ``None`` for initial creation.
        to_status: Status after the transition.
        reason: Human-readable explanation of the change.
        days_ago: Age of the transition relative to the seed timestamp.
    """

    actor: str
    from_status: TicketStatus | None
    to_status: TicketStatus
    reason: str
    days_ago: int


@dataclass(frozen=True)
class _Ticket:
    """A stable support ticket with conversation and lifecycle history.

    Attributes:
        category: Category label shown in the support queue.
        requester: Persona key for the customer who opened the ticket.
        assigned_to: Persona key for the assigned agent, when assigned.
        title: Summary displayed in ticket lists.
        team: Support team responsible for the ticket.
        status: Current status after applying seeded transitions.
        priority: Current priority of the ticket.
        messages: Public messages and private staff notes.
        transitions: Ordered lifecycle history for the ticket.
        resolved_days_ago: Age of resolution, when resolved.
        closed_days_ago: Age of closure, when closed.
    """

    category: str
    requester: str
    assigned_to: str | None
    title: str
    team: str
    status: TicketStatus
    priority: TicketPriority
    messages: tuple[_TicketMessageFixture, ...]
    transitions: tuple[_TicketTransitionFixture, ...]
    resolved_days_ago: int | None = None
    closed_days_ago: int | None = None


@dataclass(frozen=True)
class _KnowledgeSourceFixture:
    """A ready, disabled, or pending demo knowledge source.

    Attributes:
        name: Display name used in the knowledge source list.
        source_type: How the source content was provided.
        content_type: MIME or textual content type, when present.
        content: Source body stored in the fixture.
        origin_uri: Optional source URL or origin identifier.
        enabled: Whether the source is available to AI workflows.
        status: Ingestion status represented by the fixture.
        ingestion_error: Optional error shown for failed ingestion.
    """

    name: str
    source_type: KnowledgeSourceType
    content_type: str | None
    content: str | None
    origin_uri: str | None = None
    enabled: bool = True
    status: KnowledgeSourceStatus = KnowledgeSourceStatus.READY
    ingestion_error: str | None = None


PERSONAS = (
    _Persona(
        "agent",
        "Riley Chen",
        "riley-chen",
        "agent@ignite.test",
        RoleSlug.AGENT,
    ),
    _Persona(
        "customer",
        "Morgan Lee",
        "morgan-lee",
        "customer@ignite.test",
        RoleSlug.USER,
    ),
    _Persona(
        "contributor",
        "Sam Taylor",
        "sam-taylor",
        "contributor@ignite.test",
        RoleSlug.USER,
    ),
    _Persona(
        "invited",
        "Alex Jordan",
        "alex-jordan",
        "invited@ignite.test",
        RoleSlug.USER,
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

TICKETS = (
    _Ticket(
        "account-access",
        "customer",
        "agent",
        "Password reset link expired",
        "Customer Support",
        TicketStatus.OPEN,
        TicketPriority.HIGH,
        (
            _TicketMessageFixture(
                "customer",
                "The reset link says it has expired even though I requested "
                "it a few minutes ago.",
                days_ago=4,
            ),
            _TicketMessageFixture(
                "agent",
                "I have issued a fresh link. Please check your inbox and "
                "spam folder.",
                days_ago=3,
            ),
            _TicketMessageFixture(
                "agent",
                "Check whether the email provider is delaying delivery.",
                is_internal=True,
                days_ago=3,
            ),
            _TicketMessageFixture(
                "customer",
                "The new link worked. Thank you!",
                days_ago=2,
            ),
        ),
        (
            _TicketTransitionFixture(
                "customer",
                None,
                TicketStatus.OPEN,
                "Ticket created",
                4,
            ),
            _TicketTransitionFixture(
                "agent",
                TicketStatus.OPEN,
                TicketStatus.PENDING,
                "Investigating email delivery",
                3,
            ),
            _TicketTransitionFixture(
                "agent",
                TicketStatus.PENDING,
                TicketStatus.OPEN,
                "Waiting for customer confirmation",
                2,
            ),
        ),
    ),
    _Ticket(
        "billing",
        "contributor",
        "agent",
        "Invoice appears to include a duplicate charge",
        "Billing",
        TicketStatus.PENDING,
        TicketPriority.URGENT,
        (
            _TicketMessageFixture(
                "contributor",
                "I see two charges for the same monthly subscription on my "
                "latest invoice.",
                days_ago=2,
            ),
            _TicketMessageFixture(
                "agent",
                "We are checking the payment ledger and will update you "
                "shortly.",
                days_ago=1,
            ),
            _TicketMessageFixture(
                "agent",
                "Compare the invoice line items with the processor event IDs.",
                is_internal=True,
                days_ago=1,
            ),
        ),
        (
            _TicketTransitionFixture(
                "contributor",
                None,
                TicketStatus.OPEN,
                "Ticket created",
                2,
            ),
            _TicketTransitionFixture(
                "agent",
                TicketStatus.OPEN,
                TicketStatus.PENDING,
                "Reviewing payment records",
                1,
            ),
        ),
    ),
    _Ticket(
        "api-access",
        "customer",
        None,
        "How do I rotate an API key?",
        "Technical Support",
        TicketStatus.OPEN,
        TicketPriority.NORMAL,
        (
            _TicketMessageFixture(
                "customer",
                "I need to replace an API key without interrupting active "
                "integrations.",
                days_ago=1,
            ),
        ),
        (
            _TicketTransitionFixture(
                "customer",
                None,
                TicketStatus.OPEN,
                "Ticket created",
                1,
            ),
        ),
    ),
    _Ticket(
        "profile",
        "contributor",
        "agent",
        "Update the organization profile",
        "Customer Support",
        TicketStatus.RESOLVED,
        TicketPriority.LOW,
        (
            _TicketMessageFixture(
                "contributor",
                "Our company name changed. Where can an administrator update "
                "it?",
                days_ago=8,
            ),
            _TicketMessageFixture(
                "agent",
                "An administrator can update the organization details from "
                "Settings.",
                days_ago=7,
            ),
        ),
        (
            _TicketTransitionFixture(
                "contributor",
                None,
                TicketStatus.OPEN,
                "Ticket created",
                8,
            ),
            _TicketTransitionFixture(
                "agent",
                TicketStatus.OPEN,
                TicketStatus.RESOLVED,
                "Shared the organization settings steps",
                7,
            ),
        ),
        resolved_days_ago=7,
    ),
    _Ticket(
        "data-export",
        "customer",
        "agent",
        "Request an export of account activity",
        "Technical Support",
        TicketStatus.CLOSED,
        TicketPriority.NORMAL,
        (
            _TicketMessageFixture(
                "customer",
                "Can I download a copy of recent account activity?",
                days_ago=12,
            ),
            _TicketMessageFixture(
                "agent",
                "The activity page supports CSV downloads for administrators.",
                days_ago=11,
            ),
            _TicketMessageFixture(
                "customer",
                "That answered my question. Please close this request.",
                days_ago=10,
            ),
        ),
        (
            _TicketTransitionFixture(
                "customer",
                None,
                TicketStatus.OPEN,
                "Ticket created",
                12,
            ),
            _TicketTransitionFixture(
                "agent",
                TicketStatus.OPEN,
                TicketStatus.RESOLVED,
                "Provided export instructions",
                11,
            ),
            _TicketTransitionFixture(
                "customer",
                TicketStatus.RESOLVED,
                TicketStatus.CLOSED,
                "Customer confirmed resolution",
                10,
            ),
        ),
        resolved_days_ago=11,
        closed_days_ago=10,
    ),
)

KNOWLEDGE_SOURCES = (
    _KnowledgeSourceFixture(
        "Account access and password reset",
        KnowledgeSourceType.MANUAL,
        "text/markdown",
        (
            "# Account access\n\n"
            "Users can sign in with their email address and password. If a "
            "password is forgotten, choose **Forgot password** on the sign-in "
            "page. Reset links expire after 30 minutes and can only be used "
            "once. Request a new link if the previous link has expired.\n\n"
            "For an invitation, open the invitation email and follow its "
            "unique link to choose a password. An administrator can resend "
            "an invitation from the user directory."
        ),
    ),
    _KnowledgeSourceFixture(
        "API authentication and key rotation",
        KnowledgeSourceType.UPLOAD,
        "text/markdown",
        (
            "# API authentication\n\n"
            "Send API credentials in the `Authorization: Bearer <token>` "
            "header over HTTPS. Never put a token in a URL or commit one to "
            "source control.\n\n"
            "To rotate a key, create a replacement key, update the "
            "integration to use it, verify successful requests, and then "
            "revoke the previous key. Keep both keys active only for the "
            "short transition window."
        ),
    ),
    _KnowledgeSourceFixture(
        "Billing, invoices, and refunds",
        KnowledgeSourceType.MANUAL,
        "text/markdown",
        (
            "# Billing support\n\n"
            "Invoices are available from **Settings → Billing**. A duplicate "
            "charge report should include the invoice number, charge date, "
            "and the last four digits of the payment method; never request "
            "full card details.\n\n"
            "Refund requests are reviewed within five business days. "
            "Approved refunds are returned to the original payment method "
            "and may take 5 to 10 business days to appear."
        ),
    ),
    _KnowledgeSourceFixture(
        "Ticket priorities and response targets",
        KnowledgeSourceType.MANUAL,
        "text/markdown",
        (
            "# Support priorities\n\n"
            "Urgent requests describe a service-wide outage or a security "
            "incident. High priority requests block an important workflow. "
            "Normal requests are standard questions, and low priority "
            "requests are suggestions or cosmetic issues.\n\n"
            "Agents can claim unassigned tickets, add private notes for "
            "staff, and change ticket status as work progresses. Private "
            "notes are never visible to the requester."
        ),
        enabled=False,
        status=KnowledgeSourceStatus.DISABLED,
    ),
    _KnowledgeSourceFixture(
        "Public product documentation (URL sync demo)",
        KnowledgeSourceType.URL,
        None,
        None,
        origin_uri="https://docs.ignite.test/support",
        status=KnowledgeSourceStatus.PENDING,
    ),
    _KnowledgeSourceFixture(
        "Legacy setup guide (sync needs attention)",
        KnowledgeSourceType.URL,
        None,
        None,
        origin_uri="https://docs.ignite.test/legacy-setup",
        status=KnowledgeSourceStatus.FAILED,
        ingestion_error="The last synchronization returned HTTP 404.",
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
        """Seed accounts, forums, tickets, knowledge, activity, and AI history.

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
            self._sync_role(personas[persona.key], roles[persona.role])
        self._sync_role(admin, roles[RoleSlug.ADMIN])

        channels = await self._channels(admin)
        threads = await self._threads(personas, channels)
        await self._tickets(personas)
        await self._knowledge()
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
        else:
            user.name = persona.name
            user.username = persona.username
            user.invitation_pending = persona.invitation_pending
        return user

    async def _user_by_email(self, email: str) -> User | None:
        """Find a user while loading roles for idempotent assignment."""
        result = await self.session.scalars(
            select(User)
            .options(selectinload(User.roles))
            .where(User.email == email),
        )
        return result.one_or_none()

    async def _roles(self) -> dict[RoleSlug, Role]:
        """Load the built-in roles needed by the demo accounts."""
        result = await self.session.scalars(
            select(Role).where(
                Role.slug.in_([role.value for role in RoleSlug]),
            ),
        )
        roles = {RoleSlug(role.slug): role for role in result.all()}
        if set(roles) != set(RoleSlug):
            message = "Run the RBAC seeder before the demo data seeder."
            raise RuntimeError(message)
        return roles

    @staticmethod
    def _sync_role(user: User, role: Role) -> None:
        """Keep a seeded account on its single canonical built-in role."""
        if user.roles != [role]:
            user.roles[:] = [role]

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
            else:
                channel.name = fixture.name
                channel.description = fixture.description
                channel.user_id = admin.id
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
            else:
                thread.channel_id = channels[fixture.channel].id
                thread.user_id = personas[fixture.author].id
                thread.title = fixture.title
                thread.body = fixture.body
                thread.assigned_to_id = (
                    personas[fixture.assigned_to].id
                    if fixture.assigned_to is not None
                    else None
                )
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

    async def _tickets(self, personas: dict[str, User]) -> None:
        """Create demo tickets with realistic queues and private histories."""
        now = datetime.now(UTC)
        for fixture in TICKETS:
            requester = personas[fixture.requester]
            result = await self.session.scalars(
                select(Ticket)
                .options(
                    selectinload(Ticket.conversation).selectinload(
                        TicketConversation.messages,
                    ),
                    selectinload(Ticket.status_history),
                )
                .where(
                    Ticket.source == "demo",
                    Ticket.requester_id == requester.id,
                    Ticket.category == fixture.category,
                ),
            )
            ticket = result.one_or_none()
            created_at = now - timedelta(
                days=fixture.transitions[0].days_ago,
            )
            updated_at = now - timedelta(days=fixture.messages[-1].days_ago)
            if ticket is None:
                ticket = Ticket(
                    requester_id=requester.id,
                    source="demo",
                    created_at=created_at,
                    conversation=TicketConversation(),
                )
                self.session.add(ticket)

            ticket.requester_id = requester.id
            ticket.assigned_to_id = (
                personas[fixture.assigned_to].id
                if fixture.assigned_to is not None
                else None
            )
            ticket.title = fixture.title
            ticket.category = fixture.category
            ticket.team = fixture.team
            ticket.status = fixture.status.value
            ticket.priority = fixture.priority.value
            ticket.resolved_at = (
                now - timedelta(days=fixture.resolved_days_ago)
                if fixture.resolved_days_ago is not None
                else None
            )
            ticket.closed_at = (
                now - timedelta(days=fixture.closed_days_ago)
                if fixture.closed_days_ago is not None
                else None
            )
            ticket.created_at = created_at
            ticket.updated_at = updated_at

            conversation = ticket.conversation
            conversation.messages[:] = [
                TicketMessage(
                    author_id=personas[message.author].id,
                    body=message.body,
                    is_internal=message.is_internal,
                    created_at=now - timedelta(days=message.days_ago),
                )
                for message in fixture.messages
            ]
            ticket.status_history[:] = [
                TicketStatusHistory(
                    actor_id=personas[transition.actor].id,
                    from_status=(
                        transition.from_status.value
                        if transition.from_status is not None
                        else None
                    ),
                    to_status=transition.to_status.value,
                    reason=transition.reason,
                    created_at=now - timedelta(days=transition.days_ago),
                )
                for transition in fixture.transitions
            ]

    async def _knowledge(self) -> None:
        """Ensure demo knowledge content and source lifecycle examples exist."""
        now = datetime.now(UTC)
        base = await self._knowledge_base()

        for fixture in KNOWLEDGE_SOURCES:
            await self._sync_knowledge_source(base, fixture, now)

    async def _knowledge_base(self) -> KnowledgeBase:
        """Create the demo knowledge base when it has not been seeded.

        Returns:
            The base that owns the demo knowledge sources.
        """
        base = await self.session.get(KnowledgeBase, 1)
        if base is None:
            base = KnowledgeBase(id=1)
            self.session.add(base)
        base.name = "Ignite Support Library"
        base.description = (
            "Approved product, account, API, billing, and support guidance "
            "for answering customer questions."
        )
        await self.session.flush()
        return base

    async def _sync_knowledge_source(
        self,
        base: KnowledgeBase,
        fixture: _KnowledgeSourceFixture,
        now: datetime,
    ) -> None:
        """Synchronize one source fixture and its document version.

        Args:
            base: Demo knowledge base that owns the fixture.
            fixture: Source data to apply idempotently.
            now: Shared seed timestamp for lifecycle fields.
        """
        checksum_input = (
            fixture.content
            if fixture.content is not None
            else fixture.origin_uri or ""
        )
        content_checksum = sha256(checksum_input.encode("utf-8")).hexdigest()
        result = await self.session.scalars(
            select(KnowledgeSource)
            .options(selectinload(KnowledgeSource.documents))
            .where(
                or_(
                    KnowledgeSource.name == fixture.name,
                    KnowledgeSource.checksum == content_checksum,
                ),
            ),
        )
        source = result.one_or_none()
        if source is None:
            source = KnowledgeSource(knowledge_base_id=base.id)
            self.session.add(source)

        synced_at = (
            None
            if fixture.source_type is KnowledgeSourceType.URL
            else now - timedelta(days=1)
        )
        source.knowledge_base_id = base.id
        source.name = fixture.name
        source.source_type = fixture.source_type.value
        source.status = fixture.status.value
        source.content_type = fixture.content_type
        source.origin_uri = fixture.origin_uri
        source.version = 1
        source.checksum = content_checksum
        source.enabled = fixture.enabled
        source.last_synced_at = synced_at
        source.ingestion_error = fixture.ingestion_error

        if fixture.content is None:
            source.documents.clear()
            return
        self._sync_knowledge_document(
            source,
            fixture,
            content_checksum,
            synced_at,
        )

    @staticmethod
    def _sync_knowledge_document(
        source: KnowledgeSource,
        fixture: _KnowledgeSourceFixture,
        content_checksum: str,
        synced_at: datetime | None,
    ) -> None:
        """Create or update the single document version for a source.

        Args:
            source: Source whose document collection is synchronized.
            fixture: Document metadata and content to apply.
            content_checksum: Digest shared by the source and document.
            synced_at: Timestamp when the document was processed.
        """
        document = next(
            (item for item in source.documents if item.version == 1),
            None,
        )
        if document is None:
            document = KnowledgeDocument(source_id=source.id)
        document.title = fixture.name
        document.content = fixture.content
        document.content_type = fixture.content_type
        document.origin_uri = fixture.origin_uri
        document.version = 1
        document.checksum = content_checksum
        document.metadata_json = {
            "source_type": fixture.source_type.value,
            "demo_fixture": True,
        }
        document.processed_at = synced_at
        source.documents[:] = [document]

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
        definition = ModelCatalog(self.config).resolve_definition()
        now = datetime.now(UTC)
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
                1420,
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
                900,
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
                1050,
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
            duration_ms,
        ) in fixtures:
            existing = await self.session.scalar(
                select(WorkflowRunRecord).where(
                    WorkflowRunRecord.user_id == personas[user_key].id,
                    WorkflowRunRecord.idempotency_key == idempotency_key,
                ),
            )
            run = existing or WorkflowRunRecord(
                user_id=personas[user_key].id,
                idempotency_key=idempotency_key,
            )
            run.status = status
            run.model = definition.id
            run.provider = definition.provider
            run.prompt = prompt
            run.response = response
            run.error = error
            run.error_code = "provider_unavailable" if error else None
            run.input_tokens = input_tokens
            run.output_tokens = output_tokens
            run.started_at = run.started_at or now - timedelta(
                milliseconds=duration_ms,
            )
            run.finished_at = run.finished_at or now
            run.duration_ms = duration_ms
            run.attempt_count = 1
            if existing is None:
                self.session.add(run)
