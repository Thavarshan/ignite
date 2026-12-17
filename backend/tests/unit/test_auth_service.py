"""Tests for the authentication service."""

# PyJWT overloads are partially unknown under strict mode.

import json
from typing import Any

import jwt
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from ignite.app.auth.jwt import JwtService
from ignite.app.cache.keys import user_cache_key
from ignite.app.cache.memory_cache import MemoryCache
from ignite.app.enums.role import Role
from ignite.app.events import UserAuthenticated, UserLoggedOut, UserRegistered
from ignite.app.exceptions import (
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    InvalidTokenError,
    RoleNotFoundError,
)
from ignite.app.support.repository import Config
from tests.unit.fakes import (
    RecordingDispatcher,
    build_auth_service,
    build_permission_service,
    build_role_service,
    build_user_service,
)
from tests.unit.fakes.failing_eviction_cache import FailingEvictionCache
from tests.unit.fakes.unavailable_cache import UnavailableCache

# PyJWT's published signatures are partially unknown to the type checker; see
# auth/jwt.py.
_jwt_library: Any = jwt


async def test_register_returns_user_and_token(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Register a user and issue a token for their identifier."""
    service = build_auth_service(session, jwt_config, dispatcher)

    result = await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    payload = JwtService(jwt_config).decode(result.token)
    assert result.user.id is not None
    assert payload["sub"] == str(result.user.id)
    assert result.expires_in == 3600
    assert isinstance(dispatcher.events[-1], UserRegistered)


async def test_register_rejects_duplicate_email(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Refuse to register an existing email address."""
    service = build_auth_service(session, jwt_config, dispatcher)
    await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    with pytest.raises(EmailAlreadyRegisteredError):
        await service.register(
            name="Grace",
            email="ada@example.com",
            password="password123",
        )


async def test_login_returns_token(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Authenticate valid credentials and issue a token."""
    service = build_auth_service(session, jwt_config, dispatcher)
    registered = await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    result = await service.login(
        email="ada@example.com",
        password="password123",
    )

    assert result.user.id == registered.user.id
    assert result.token
    event = dispatcher.events[-1]
    assert isinstance(event, UserAuthenticated)
    assert event.email == "ada@example.com"


async def test_login_rejects_bad_credentials(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Refuse a login with the wrong password."""
    service = build_auth_service(session, jwt_config, dispatcher)
    await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    recorded = len(dispatcher.events)

    with pytest.raises(InvalidCredentialsError):
        await service.login(
            email="ada@example.com",
            password="wrong-password",
        )

    assert len(dispatcher.events) == recorded


async def test_logout_dispatches_event(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Dispatch a logout event for the authenticated user."""
    service = build_auth_service(session, jwt_config, dispatcher)
    result = await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    await service.logout(result.user)

    event = dispatcher.events[-1]
    assert isinstance(event, UserLoggedOut)
    assert event.user_id == result.user.id

    with pytest.raises(InvalidTokenError):
        await service.user_from_token(result.token)


async def test_user_from_token(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Resolve the user referenced by a valid token."""
    service = build_auth_service(session, jwt_config, dispatcher)
    result = await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    user = await service.user_from_token(result.token)

    assert user.id == result.user.id


async def test_user_from_token_rejects_unknown_user(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Reject a token whose subject no longer exists."""
    service = build_auth_service(session, jwt_config, dispatcher)
    token, _ = JwtService(jwt_config).encode(99)

    with pytest.raises(InvalidTokenError):
        await service.user_from_token(token)


async def test_user_from_token_rejects_missing_subject(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Reject a token without a subject claim."""
    service = build_auth_service(session, jwt_config, dispatcher)
    token = _jwt_library.encode(
        {"iss": "ignite"},
        "test-secret-test-secret-test-secret",
        algorithm="HS256",
    )

    with pytest.raises(InvalidTokenError):
        await service.user_from_token(token)


async def test_user_from_token_rejects_stale_token_version(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Reject a token whose version no longer matches the user."""
    service = build_auth_service(session, jwt_config, dispatcher)
    result = await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    token, _ = JwtService(jwt_config).encode(result.user.id, version=99)

    with pytest.raises(InvalidTokenError):
        await service.user_from_token(token)


async def test_user_from_token_rejects_non_integer_version(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Reject a token whose version claim is not an integer."""
    service = build_auth_service(session, jwt_config, dispatcher)
    result = await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    token = _jwt_library.encode(
        {"sub": str(result.user.id), "ver": "current", "iss": "ignite"},
        "test-secret-test-secret-test-secret",
        algorithm="HS256",
    )

    with pytest.raises(InvalidTokenError):
        await service.user_from_token(token)


async def test_user_from_token_attaches_roles_and_permissions(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Attach role slugs and effective permissions on token resolve."""
    cache = MemoryCache()
    service = build_auth_service(
        session,
        jwt_config,
        dispatcher,
        cache=cache,
    )
    result = await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    roles = build_role_service(session)
    permissions = build_permission_service(session)
    editor = await roles.create(name="Editor")
    users_read = await permissions.create(name="users:read")
    await permissions.sync_permissions(editor.id, [users_read.id])
    await roles.sync_roles(result.user.id, [editor.id])

    fresh = await service.user_from_token(result.token)
    assert fresh.role_slugs == frozenset({"editor"})
    assert fresh.permission_names == frozenset({"users:read"})

    cached = await service.user_from_token(result.token)
    assert cached.role_slugs == frozenset({"editor"})
    assert cached.permission_names == frozenset({"users:read"})


async def test_user_without_roles_gets_no_permissions(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Attach empty access for users without any roles."""
    service = build_auth_service(session, jwt_config, dispatcher)
    result = await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    resolved = await service.user_from_token(result.token)

    assert resolved.role_slugs == frozenset()
    assert resolved.permission_names == frozenset()
    assert build_user_service(session, dispatcher) is not None


async def test_register_assigns_the_requested_role(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Assign the default role, an elevated role, or fail loudly."""
    roles = build_role_service(session)
    agent_role = await roles.create(name="Agent")
    user_role = await roles.create(name="User")
    service = build_auth_service(session, jwt_config, dispatcher)

    defaulted = await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    assert [
        role.slug for role in await roles.list_for_user(defaulted.user.id)
    ] == [
        "user",
    ]

    elevated = await service.register(
        name="Grace",
        email="grace@example.com",
        password="password123",
        role=Role.AGENT,
    )
    assert [
        role.slug for role in await roles.list_for_user(elevated.user.id)
    ] == [
        "agent",
    ]

    with pytest.raises(RoleNotFoundError):
        await service.register(
            name="Root",
            email="root@example.com",
            password="password123",
            role=Role.ADMIN,
        )
    assert agent_role.slug == "agent"
    assert user_role.slug == "user"


async def test_revoked_token_is_rejected_even_when_eviction_fails(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Reject revoked tokens from the database, not the cached snapshot."""
    cache = FailingEvictionCache()
    service = build_auth_service(session, jwt_config, dispatcher, cache=cache)
    result = await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    await service.user_from_token(result.token)

    await build_user_service(session, dispatcher, cache=cache).revoke_tokens(
        result.user.id,
    )

    with pytest.raises(InvalidTokenError):
        await service.user_from_token(result.token)


async def test_cached_access_data_never_holds_the_password_hash(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Cache only role and permission data, never credential material."""
    cache = MemoryCache()
    service = build_auth_service(session, jwt_config, dispatcher, cache=cache)
    result = await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    await service.user_from_token(result.token)

    stored = await cache.get(user_cache_key(result.user.id))
    assert stored is not None
    assert result.user.password not in stored
    assert "password" not in stored


async def test_malformed_cached_access_data_is_refetched(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Treat a malformed cache entry as a miss and rebuild it."""
    cache = MemoryCache()
    service = build_auth_service(session, jwt_config, dispatcher, cache=cache)
    result = await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    await cache.set(user_cache_key(result.user.id), "not-json")

    user = await service.user_from_token(result.token)

    assert user.role_slugs == frozenset()
    stored = await cache.get(user_cache_key(result.user.id))
    assert stored is not None
    assert json.loads(stored) == {"roles": [], "permissions": []}


async def test_cache_outage_fails_open_to_the_repositories(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Authenticate from the database when the cache is unavailable."""
    service = build_auth_service(
        session,
        jwt_config,
        dispatcher,
        cache=UnavailableCache(),
    )
    result = await service.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    user = await service.user_from_token(result.token)

    assert user.id == result.user.id
