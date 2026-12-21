"""Tests for reusable model and service concerns."""

import pytest

from ignite.app.concerns import (
    AuthorizesRequests,
    DispatchesEvents,
)
from ignite.app.events import UserUpdated
from ignite.app.exceptions import ForbiddenError
from ignite.app.models.user import User
from ignite.app.policies import UserPolicy
from ignite.app.policies.access import attach_permissions
from tests.unit.fakes import RecordingDispatcher, build_user


def test_user_has_timestamps() -> None:
    """Give the user model creation and update timestamps."""
    assert "created_at" in User.__table__.columns
    assert "updated_at" in User.__table__.columns


async def test_dispatches_events_concern(
    dispatcher: RecordingDispatcher,
) -> None:
    """Forward events to the configured dispatcher."""

    class Service(DispatchesEvents):
        def __init__(self, events: RecordingDispatcher) -> None:
            self.events = events

    service = Service(dispatcher)
    event = UserUpdated(user_id=1, name="Ada", email="ada@example.com")

    await service.dispatch(event)

    assert dispatcher.events == [event]


def test_user_policy_allows_only_own_record() -> None:
    """Allow viewing, updating and deleting only one's own record."""
    owner = build_user(1, "ada@example.com")
    other = build_user(2, "grace@example.com")
    attach_permissions(
        owner,
        roles=["user"],
        permissions=["users:read", "users:update", "users:delete"],
    )
    attach_permissions(
        other,
        roles=["user"],
        permissions=["users:read", "users:update", "users:delete"],
    )
    policy = UserPolicy()

    assert policy.view(owner, owner)
    assert policy.update(owner, owner)
    assert policy.delete(owner, owner)
    assert not policy.view(owner, other)
    assert not policy.update(owner, other)
    assert not policy.delete(owner, other)


def test_user_policy_denies_without_permission_and_allows_admin() -> None:
    """Require permissions, but let administrators bypass every check."""
    owner = build_user(1, "ada@example.com")
    other = build_user(2, "grace@example.com")
    admin = build_user(3, "root@example.com")
    attach_permissions(admin, roles=["admin"], permissions=[])
    policy = UserPolicy()

    assert not policy.view(owner, owner)
    assert not policy.update(owner, owner)
    assert not policy.delete(owner, owner)
    assert policy.view(admin, other)
    assert policy.update(admin, other)
    assert policy.delete(admin, other)


def test_authorizes_requests_raises_forbidden() -> None:
    """Raise when the policy denies the action, pass otherwise."""
    owner = build_user(1, "ada@example.com")
    other = build_user(2, "grace@example.com")
    attach_permissions(owner, roles=["user"], permissions=["users:read"])
    policy = UserPolicy()
    controller = AuthorizesRequests()

    controller.authorize(policy.view(owner, owner))

    with pytest.raises(ForbiddenError):
        controller.authorize(policy.view(owner, other))
