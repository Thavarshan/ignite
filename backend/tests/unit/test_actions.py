"""Tests for single-purpose actions."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from ignite.app.actions.delete_user import DeleteUserAction
from ignite.app.actions.invite_user import InviteUserAction
from ignite.app.actions.login import LoginUserAction
from ignite.app.actions.register_user import RegisterUserAction
from ignite.app.actions.update_user import UpdateUserAction
from ignite.app.enums.role import Role
from ignite.app.events import UserInvited
from ignite.app.exceptions.role_not_found_error import RoleNotFoundError
from ignite.app.support.repository import Config
from tests.unit.fakes import (
    RecordingDispatcher,
    build_auth_service,
    build_invitation_service,
    build_user_service,
)


async def test_update_user_action(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Update a user from a validated request."""
    users = build_user_service(session, dispatcher)
    user = await users.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    action = UpdateUserAction(users)

    updated = await action.execute(
        user.id,
        name="Ada Lovelace",
    )

    assert updated.name == "Ada Lovelace"


async def test_delete_user_action(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Delete a user by identifier."""
    users = build_user_service(session, dispatcher)
    user = await users.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    action = DeleteUserAction(users)

    await action.execute(user.id)

    assert list(await users.list()) == []


async def test_register_user_action(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Register a user and return a token."""
    action = RegisterUserAction(
        build_auth_service(session, jwt_config, dispatcher),
    )

    result = await action.execute(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    assert result.user.email == "ada@example.com"
    assert result.token


async def test_invite_user_action_creates_user_and_dispatches_invitation(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Create a user with the default role and dispatch an invitation."""
    action = InviteUserAction(
        build_invitation_service(session, dispatcher),
    )

    user = await action.execute(name="Grace Hopper", email="grace@example.com")

    assert user.email == "grace@example.com"
    assert user.username == "grace-hopper"
    invitations = [e for e in dispatcher.events if isinstance(e, UserInvited)]
    assert len(invitations) == 1
    assert invitations[0].email == "grace@example.com"
    assert invitations[0].user_id == user.id


async def test_invite_user_action_rejects_an_unseeded_elevated_role(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Refuse an elevated role that has not been seeded."""
    action = InviteUserAction(
        build_invitation_service(session, dispatcher),
    )

    with pytest.raises(RoleNotFoundError):
        await action.execute(
            name="Grace Hopper",
            email="grace@example.com",
            role=Role.AGENT,
        )


async def test_login_user_action(
    session: AsyncSession,
    jwt_config: Config,
    dispatcher: RecordingDispatcher,
) -> None:
    """Log a registered user in."""
    auth = build_auth_service(session, jwt_config, dispatcher)
    await auth.register(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    action = LoginUserAction(auth)

    result = await action.execute(
        email="ada@example.com",
        password="password123",
    )

    assert result.token
