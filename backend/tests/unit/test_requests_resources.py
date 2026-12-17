"""Tests for request payloads and API resources."""

from typing import Any

import pytest
from pydantic import ValidationError

from ignite.app.auth.result import AuthResult
from ignite.app.enums.role import Role
from ignite.app.http.requests.login_user import LoginUserRequest
from ignite.app.http.requests.store_user import StoreUserRequest
from ignite.app.http.requests.update_user import UpdateUserRequest
from ignite.app.http.resources.auth import AuthResource
from ignite.app.http.resources.user import UserResource
from ignite.app.http.resources.users import UsersResource
from tests.unit.fakes import build_user


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "", "email": "ada@example.com", "password": "password123"},
        {"name": "Ada", "email": "invalid", "password": "password123"},
        {"name": "Ada", "email": "ada@example.com", "password": "short"},
    ],
)
def test_store_user_request_rejects_invalid_payloads(
    payload: dict[str, Any],
) -> None:
    """Reject invalid registration payloads."""
    with pytest.raises(ValidationError):
        StoreUserRequest(**payload)


@pytest.mark.parametrize(
    "request_model",
    [StoreUserRequest, UpdateUserRequest, LoginUserRequest],
)
def test_user_requests_reject_unknown_fields(
    request_model: type[StoreUserRequest]
    | type[UpdateUserRequest]
    | type[LoginUserRequest],
) -> None:
    """Reject unknown fields in every request payload."""
    with pytest.raises(ValidationError):
        request_model.model_validate({"unexpected": "value"})


def test_update_user_request_defaults_to_none() -> None:
    """Allow partial updates."""
    request = UpdateUserRequest()

    assert request.name is None
    assert request.email is None
    assert request.password is None


def test_login_user_request() -> None:
    """Accept a valid login payload."""
    request = LoginUserRequest(
        email="ada@example.com",
        password="password123",
    )

    assert request.email == "ada@example.com"


def test_user_resource_from_model() -> None:
    """Serialise a user model without its password."""
    resource = UserResource.model_validate(build_user())

    assert resource.id == 1
    assert resource.name == "Ada"
    assert "password" not in resource.model_dump()


def test_users_resource() -> None:
    """Serialise a collection of users."""
    resource = UsersResource(data=[UserResource.model_validate(build_user())])

    assert len(resource.data) == 1
    assert resource.data[0].email == "ada@example.com"


def test_auth_resource_from_result() -> None:
    """Serialise an authentication result."""
    result = AuthResult(user=build_user(), token="token-value", expires_in=3600)

    resource = AuthResource.from_result(result)

    assert resource.token == "token-value"
    assert resource.token_type == "Bearer"
    assert resource.expires_in == 3600
    assert resource.user.email == "ada@example.com"


def test_store_user_request_defaults_to_the_user_role() -> None:
    """Assign the predefined user role unless one is supplied."""
    payload: dict[str, Any] = {
        "name": "Ada",
        "email": "ada@example.com",
        "password": "password123",
    }

    assert StoreUserRequest(**payload).role is Role.USER
    assert StoreUserRequest(**payload, role=Role.AGENT).role is Role.AGENT
    assert StoreUserRequest(**payload, role=Role.ADMIN).role is Role.ADMIN


def test_store_user_request_rejects_unknown_roles() -> None:
    """Accept only predefined role values."""
    with pytest.raises(ValidationError):
        StoreUserRequest.model_validate(
            {
                "name": "Ada",
                "email": "ada@example.com",
                "password": "password123",
                "role": "superuser",
            },
        )
