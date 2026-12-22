"""Integration tests for the password reset API."""

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from tests.integration.helpers import auth_header, register_user
from tests.unit.fakes import RecordingDispatcher, build_user_service


async def test_reset_request_does_not_disclose_account_existence(
    client: httpx.AsyncClient,
) -> None:
    """Known and unknown addresses receive the same generic response."""
    await register_user(client)

    known = await client.post(
        "/v1/password/forgot",
        json={"email": "ada@example.com"},
    )
    unknown = await client.post(
        "/v1/password/forgot",
        json={"email": "nobody@example.com"},
    )

    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json()
    assert known.json()["message"] == (
        "If an account exists for that email, password reset instructions "
        "will be sent."
    )


async def test_reset_changes_password_consumes_link_and_revokes_tokens(
    client: httpx.AsyncClient,
    session: AsyncSession,
) -> None:
    """A reset link works once and invalidates all previously issued tokens."""
    registered = await register_user(client)
    users = build_user_service(session, RecordingDispatcher())
    user = await users.get(registered["user"]["id"])
    reset_token = await users.issue_password_reset_token(user.id)
    await session.commit()
    request = {"token": reset_token, "password": "reset-password-123"}

    reset = await client.post("/v1/password/reset", json=request)
    reused = await client.post("/v1/password/reset", json=request)
    old_session = await client.get(
        "/v1/me",
        headers=auth_header(registered["token"]),
    )
    login = await client.post(
        "/v1/login",
        json={
            "email": "ada@example.com",
            "password": "reset-password-123",
        },
    )

    assert reset.status_code == 204
    assert reused.status_code == 422
    assert reused.json()["code"] == "invalid_password_reset_token"
    assert old_session.status_code == 401
    assert login.status_code == 200


async def test_reset_rejects_invalid_tokens_and_short_passwords(
    client: httpx.AsyncClient,
) -> None:
    """Reject unknown links and enforce the shared new-password policy."""
    invalid_token = await client.post(
        "/v1/password/reset",
        json={"token": "unknown-token", "password": "password123"},
    )
    invalid_password = await client.post(
        "/v1/password/reset",
        json={"token": "unknown-token", "password": "short"},
    )

    assert invalid_token.status_code == 422
    assert invalid_token.json()["code"] == "invalid_password_reset_token"
    assert invalid_password.status_code == 422
    assert invalid_password.json()["code"] == "validation_error"
