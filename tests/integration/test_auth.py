"""Integration tests for JWT authentication."""

from collections.abc import Iterator

import httpx
import pytest

from ignite.app.auth.jwt import JwtService
from ignite.app.foundation.loader import load_config
from ignite.app.http.controllers.auth import registration_open
from ignite.app.support.repository import Config
from tests.integration.helpers import (
    admin_headers,
    auth_header,
    register_user,
)

REGISTER: dict[str, str] = {
    "name": "Ada",
    "email": "ada@example.com",
    "password": "password123",
}


async def test_register_returns_token_and_user(
    client: httpx.AsyncClient,
) -> None:
    """Register a user and return an access token."""
    body = await register_user(client)

    assert body["token_type"] == "Bearer"
    assert body["expires_in"] == 3600
    assert body["user"]["email"] == "ada@example.com"
    assert "password" not in body["user"]


async def test_register_rejects_duplicate_email(
    client: httpx.AsyncClient,
) -> None:
    """Refuse to register an existing email."""
    await register_user(client)

    response = await client.post("/v1/register", json=REGISTER)

    assert response.status_code == 422
    assert response.json()["message"] == (
        "The email ada@example.com is already registered."
    )
    assert response.json()["code"] == "email_already_registered"


async def test_register_validates_payload(
    client: httpx.AsyncClient,
) -> None:
    """Return structured validation errors."""
    response = await client.post(
        "/v1/register",
        json={"name": "", "email": "bad", "password": "short"},
    )

    assert response.status_code == 422
    payload = response.json()
    assert payload["message"] == "The request payload is invalid."
    assert payload["code"] == "validation_error"
    assert set(payload["errors"]) == {"name", "email", "password"}


async def test_login_returns_token(client: httpx.AsyncClient) -> None:
    """Authenticate valid credentials."""
    await register_user(client)

    response = await client.post(
        "/v1/login",
        json={
            "email": "ada@example.com",
            "password": "password123",
        },
    )

    assert response.status_code == 200
    assert response.json()["token"]


async def test_login_rejects_bad_credentials(
    client: httpx.AsyncClient,
) -> None:
    """Reject a login with the wrong password."""
    await register_user(client)

    response = await client.post(
        "/v1/login",
        json={
            "email": "ada@example.com",
            "password": "wrong-password",
        },
    )

    assert response.status_code == 422
    assert response.json()["message"] == (
        "These credentials do not match our records."
    )
    assert response.json()["code"] == "invalid_credentials"


async def test_me_returns_current_user(client: httpx.AsyncClient) -> None:
    """Return the user referenced by the token."""
    body = await register_user(client)

    response = await client.get(
        "/v1/me",
        headers=auth_header(body["token"]),
    )

    assert response.status_code == 200
    assert response.json()["email"] == "ada@example.com"


async def test_me_requires_authentication(
    client: httpx.AsyncClient,
) -> None:
    """Reject a request without a bearer token."""
    response = await client.get("/v1/me")

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


async def test_me_rejects_invalid_token(client: httpx.AsyncClient) -> None:
    """Reject a token that cannot be verified."""
    response = await client.get(
        "/v1/me",
        headers=auth_header("not-a-token"),
    )

    assert response.status_code == 401


async def test_me_rejects_expired_token(client: httpx.AsyncClient) -> None:
    """Reject a token whose lifetime has elapsed."""
    config = load_config()
    guard = config.section("auth.guards.api")
    expired = Config(
        {
            "app": config.section("app"),
            "auth": {
                "default": "api",
                "guards": {"api": {**guard, "ttl": -1}},
            },
        },
    )
    token, _ = JwtService(expired).encode(1)

    response = await client.get(
        "/v1/me",
        headers=auth_header(token),
    )

    assert response.status_code == 401


async def test_logout(client: httpx.AsyncClient) -> None:
    """End an authenticated request."""
    body = await register_user(client)

    response = await client.post(
        "/v1/logout",
        headers=auth_header(body["token"]),
    )

    assert response.status_code == 204


async def test_logout_revokes_the_token(
    client: httpx.AsyncClient,
) -> None:
    """Reject the token used to log out on later requests."""
    body = await register_user(client)
    headers = auth_header(body["token"])

    await client.post("/v1/logout", headers=headers)
    response = await client.get("/v1/me", headers=headers)

    assert response.status_code == 401


async def test_password_change_revokes_the_token(
    client: httpx.AsyncClient,
) -> None:
    """Reject tokens issued before a password change."""
    body = await register_user(client)
    headers = auth_header(body["token"])
    username = body["user"]["username"]

    updated = await client.put(
        f"/v1/users/{username}",
        headers=headers,
        json={"password": "new-password-123"},
    )
    assert updated.status_code == 200

    rejected = await client.get("/v1/me", headers=headers)
    assert rejected.status_code == 401

    logged_in = await client.post(
        "/v1/login",
        json={"email": "ada@example.com", "password": "new-password-123"},
    )
    assert logged_in.status_code == 200


async def test_user_list_contains_only_the_current_user(
    client: httpx.AsyncClient,
) -> None:
    """Never expose other users through the collection endpoint."""
    first = await register_user(client)
    await register_user(client, email="grace@example.com")

    response = await client.get(
        "/v1/users",
        headers=auth_header(first["token"]),
    )

    assert response.status_code == 200
    assert [user["email"] for user in response.json()["data"]] == [
        "ada@example.com",
    ]


async def test_user_cannot_access_another_user(
    client: httpx.AsyncClient,
) -> None:
    """Show only a public profile of another user, and forbid changes."""
    first = await register_user(client)
    second = await register_user(client, email="grace@example.com")
    headers = auth_header(first["token"])
    other_username = second["user"]["username"]

    shown = await client.get(f"/v1/users/{other_username}", headers=headers)
    updated = await client.put(
        f"/v1/users/{other_username}",
        headers=headers,
        json={"name": "Grace Hopper"},
    )
    deleted = await client.delete(
        f"/v1/users/{other_username}",
        headers=headers,
    )

    assert shown.status_code == 200
    assert "email" not in shown.json()
    assert updated.status_code == 403
    assert deleted.status_code == 403


async def test_register_assigns_the_default_user_role(
    client: httpx.AsyncClient,
) -> None:
    """Newly registered users receive the default user role."""
    body = await register_user(client)
    headers = await admin_headers(client)

    roles = await client.get(
        f"/v1/users/{body['user']['username']}/roles",
        headers=headers,
    )

    assert roles.status_code == 200
    assert [item["slug"] for item in roles.json()["data"]] == ["user"]


async def test_register_rejects_elevated_roles_for_anonymous_callers(
    client: httpx.AsyncClient,
) -> None:
    """Only administrators may register agent or admin accounts."""
    response = await client.post(
        "/v1/register",
        json={**REGISTER, "role": "agent"},
    )

    assert response.status_code == 403
    assert response.json()["code"] == "forbidden"


async def test_admin_can_register_an_agent_account(
    client: httpx.AsyncClient,
) -> None:
    """Administrators may create elevated accounts in one request."""
    admin = await admin_headers(client)
    response = await client.post(
        "/v1/register",
        headers=admin,
        json={
            "name": "Agent",
            "email": "agent@example.com",
            "password": "password123",
            "role": "agent",
        },
    )
    assert response.status_code == 201
    username = response.json()["user"]["username"]

    roles = await client.get(
        f"/v1/users/{username}/roles",
        headers=admin,
    )

    assert roles.status_code == 200
    assert [item["slug"] for item in roles.json()["data"]] == ["agent"]


async def test_register_rejects_unknown_roles(
    client: httpx.AsyncClient,
) -> None:
    """Accept only predefined role values at registration."""
    response = await client.post(
        "/v1/register",
        json={**REGISTER, "role": "superuser"},
    )

    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"
    assert "role" in response.json()["errors"]


async def test_register_rejects_password_over_72_bytes(
    client: httpx.AsyncClient,
) -> None:
    """Answer 422, never 500, when a password is too long for bcrypt."""
    for password in ("a" * 100, "😀" * 30):
        response = await client.post(
            "/v1/register",
            json={**REGISTER, "password": password},
        )

        assert response.status_code == 422
        assert response.json()["code"] == "validation_error"
        assert "password" in response.json()["errors"]


async def test_login_rejects_password_over_72_bytes(
    client: httpx.AsyncClient,
) -> None:
    """Answer 422, never 500, for an oversized password on login."""
    await register_user(client)

    for email in ("ada@example.com", "nobody@example.com"):
        response = await client.post(
            "/v1/login",
            json={"email": email, "password": "😀" * 30},
        )

        assert response.status_code == 422
        assert "password" in response.json()["errors"]


async def test_password_of_exactly_72_bytes_can_register_and_log_in(
    client: httpx.AsyncClient,
) -> None:
    """Support the longest password bcrypt can hash."""
    password = "😀" * 18
    await register_user(client, password=password)

    response = await client.post(
        "/v1/login",
        json={"email": "ada@example.com", "password": password},
    )

    assert response.status_code == 200


async def test_failed_logins_count_toward_the_client_limit(
    client: httpx.AsyncClient,
) -> None:
    """Throttle repeated wrong passwords, so guessing cannot be unlimited."""
    attempts = [
        await client.post(
            "/v1/login",
            json={"email": "admin@example.com", "password": "wrong-password"},
        )
        for _ in range(7)
    ]

    statuses = [response.status_code for response in attempts]
    assert statuses[0] == 422
    assert 429 in statuses
    assert attempts[statuses.index(429)].headers["Retry-After"] == "60"


@pytest.fixture
def closed_registration(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Turn anonymous sign-up off."""
    monkeypatch.setenv("AUTH_REGISTRATION", "closed")
    load_config.cache_clear()
    yield
    monkeypatch.undo()
    load_config.cache_clear()


@pytest.mark.usefixtures("closed_registration")
async def test_closed_registration_refuses_anonymous_sign_up(
    client: httpx.AsyncClient,
) -> None:
    """Answer 403 registration_closed when sign-up is closed."""
    response = await client.post(
        "/v1/register",
        json={
            "name": "Ada",
            "email": "ada@example.com",
            "password": "password123",
        },
    )

    assert response.status_code == 403
    assert response.json()["code"] == "registration_closed"


@pytest.mark.usefixtures("closed_registration")
async def test_closed_registration_still_lets_an_admin_create_users(
    client: httpx.AsyncClient,
) -> None:
    """Let an authenticated administrator register users."""
    headers = await admin_headers(client)

    response = await client.post(
        "/v1/register",
        headers=headers,
        json={
            "name": "Grace",
            "email": "grace@example.com",
            "password": "password123",
        },
    )

    assert response.status_code == 201


@pytest.mark.parametrize(
    ("setting", "env", "expected"),
    [
        ("", "local", True),
        ("", "production", False),
        ("", "staging", False),
        ("open", "production", True),
        ("closed", "local", False),
        ("OPEN", "production", True),
    ],
)
def test_registration_defaults_to_closed_outside_local(
    setting: str,
    env: str,
    expected: bool,
) -> None:
    """Keep sign-up closed unless it was opened or the app is local."""
    config = Config({"auth": {"registration": setting}, "app": {"env": env}})

    assert registration_open(config) is expected


def test_the_shipped_default_is_the_secure_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Resolve to closed when nothing is configured in production."""
    monkeypatch.delenv("AUTH_REGISTRATION")
    monkeypatch.setenv("APP_ENV", "production")
    load_config.cache_clear()
    try:
        assert registration_open(load_config()) is False
    finally:
        monkeypatch.undo()
        load_config.cache_clear()
