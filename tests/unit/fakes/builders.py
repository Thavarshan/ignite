"""Builders for test users and services.

This module implements the builders that assemble users and services for tests.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

import yaml

from ignite.app.auth.jwt import JwtService
from ignite.app.events.dispatcher import SyncEventDispatcher
from ignite.app.foundation.loader import CONFIG_DIR, resolve_values
from ignite.app.models.user import User
from ignite.app.repositories.channel import SqlChannelRepository
from ignite.app.repositories.permission import SqlPermissionRepository
from ignite.app.repositories.reply import SqlReplyRepository
from ignite.app.repositories.role import SqlRoleRepository
from ignite.app.repositories.thread import SqlThreadRepository
from ignite.app.repositories.user import SqlUserRepository
from ignite.app.services.auth import AuthService
from ignite.app.services.channel import ChannelService
from ignite.app.services.invitation import InvitationService
from ignite.app.services.permission import PermissionService
from ignite.app.services.reply import ReplyService
from ignite.app.services.role import RoleService
from ignite.app.services.thread import ThreadService
from ignite.app.services.user import UserService
from ignite.app.support.hashing import BcryptHasher
from ignite.app.support.repository import Config

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from ignite.app.contracts.cache import Cache
    from ignite.app.contracts.event_dispatcher import EventDispatcher
    from tests.unit.fakes.recording_dispatcher import RecordingDispatcher


def build_user(
    user_id: int = 1,
    email: str = "ada@example.com",
    **overrides: Any,
) -> User:
    """Build an unsaved user with sensible defaults."""
    attributes: dict[str, Any] = {
        "id": user_id,
        "name": "Ada",
        "username": f"ada-{user_id}",
        "email": email,
        "password": "hash",  # pragma: allowlist secret
        "created_at": datetime.now(UTC),
        "invitation_pending": False,
    }
    attributes.update(overrides)
    return User(**attributes)


def build_user_service(
    session: AsyncSession,
    events: RecordingDispatcher,
    cache: Cache | None = None,
) -> UserService:
    """Build a user service backed by the test session."""
    return UserService(
        users=SqlUserRepository(session),
        hasher=BcryptHasher(),
        events=events,
        roles=SqlRoleRepository(session),
        config=build_yaml_config(),
        cache=cache,
    )


def build_channel_service(
    session: AsyncSession,
    events: EventDispatcher | None = None,
) -> ChannelService:
    """Build a channel service backed by the test session."""
    return ChannelService(
        channels=SqlChannelRepository(session),
        events=events or SyncEventDispatcher({}),
    )


def build_role_service(
    session: AsyncSession,
    events: EventDispatcher | None = None,
) -> RoleService:
    """Build a role service backed by the test session."""
    return RoleService(
        roles=SqlRoleRepository(session),
        users=SqlUserRepository(session),
        events=events or SyncEventDispatcher({}),
    )


def build_permission_service(
    session: AsyncSession,
    events: EventDispatcher | None = None,
    cache: Cache | None = None,
) -> PermissionService:
    """Build a permission service backed by the test session."""
    return PermissionService(
        permissions=SqlPermissionRepository(session),
        roles=SqlRoleRepository(session),
        users=SqlUserRepository(session),
        events=events or SyncEventDispatcher({}),
        cache=cache,
    )


def build_thread_service(
    session: AsyncSession,
    events: EventDispatcher | None = None,
) -> ThreadService:
    """Build a thread service backed by the test session."""
    return ThreadService(
        threads=SqlThreadRepository(session),
        channels=SqlChannelRepository(session),
        roles=SqlRoleRepository(session),
        events=events or SyncEventDispatcher({}),
    )


def build_reply_service(
    session: AsyncSession,
    events: EventDispatcher | None = None,
) -> ReplyService:
    """Build a reply service backed by the test session."""
    dispatcher = events or SyncEventDispatcher({})
    return ReplyService(
        replies=SqlReplyRepository(session),
        threads=build_thread_service(session, dispatcher),
        events=dispatcher,
    )


def build_auth_service(
    session: AsyncSession,
    config: Config,
    events: RecordingDispatcher,
    cache: Cache | None = None,
) -> AuthService:
    """Build an auth service backed by the test session."""
    return AuthService(
        users=build_user_service(session, events, cache=cache),
        tokens=JwtService(config),
        events=events,
        roles=build_role_service(session),
        permissions=build_permission_service(session),
        cache=cache,
        user_ttl=60,
    )


def build_invitation_service(
    session: AsyncSession,
    events: RecordingDispatcher,
) -> InvitationService:
    """Build an invitation service backed by the test session."""
    return InvitationService(
        users=build_user_service(session, events),
        roles=build_role_service(session),
        events=events,
    )


def build_yaml_config(**sections: Any) -> Config:
    """Build the YAML configuration, replacing the given top-level sections.

    Args:
        sections: Replacement values keyed by top-level section name.

    Returns:
        The configuration loaded from the YAML files, with sections replaced.
    """
    values: dict[str, Any] = {}
    for path in sorted(CONFIG_DIR.glob("*.yaml")):
        values[path.stem] = resolve_values(yaml.safe_load(path.read_text()))
    values.update(sections)
    return Config(values)
