"""Tests for JSON Web Token handling."""

import pytest

from ignite.app.auth.jwt import JwtService
from ignite.app.exceptions import InvalidTokenError
from ignite.app.support.repository import Config

APP_KEY = "test-secret-test-secret-test-secret"


def _config(**guard: object) -> Config:
    """Build a configuration whose signing key is ``app.key``."""
    return Config(
        {
            "app": {"key": APP_KEY},
            "auth": {"default": "api", "guards": {"api": guard}},
        },
    )


def test_encode_and_decode_round_trip(jwt_config: Config) -> None:
    """Issue a token and read its subject back."""
    service = JwtService(jwt_config)

    token, expires_in = service.encode(42)
    payload = service.decode(token)

    assert expires_in == 3600
    assert payload["sub"] == "42"
    assert payload["ver"] == 0
    assert payload["iss"] == "ignite"


def test_decode_rejects_invalid_token(jwt_config: Config) -> None:
    """Reject tokens that are not signed correctly."""
    service = JwtService(jwt_config)

    with pytest.raises(InvalidTokenError):
        service.decode("not-a-real-token")


def test_decode_rejects_expired_token() -> None:
    """Reject tokens whose lifetime has already elapsed."""
    service = JwtService(_config(ttl=-1))

    token, _ = service.encode(1)

    with pytest.raises(InvalidTokenError):
        service.decode(token)


def test_decode_rejects_unexpected_issuer(jwt_config: Config) -> None:
    """Reject tokens issued by a different application."""
    service = JwtService(jwt_config)
    token, _ = service.encode(1)

    with pytest.raises(InvalidTokenError):
        JwtService(_config(issuer="somewhere-else")).decode(token)


def test_signing_key_is_the_application_key() -> None:
    """Sign tokens with ``app.key`` and ignore any guard-level secret."""
    config = Config(
        {
            "app": {"key": "application-key"},
            "auth": {
                "default": "api",
                "guards": {"api": {"secret": "ignored-guard-secret"}},
            },
        },
    )

    assert JwtService(config).secret == "application-key"


def test_missing_application_key_raises() -> None:
    """Refuse to build a signer without an application key."""
    config = Config({"app": {"key": ""}, "auth": {"default": "api"}})

    with pytest.raises(RuntimeError, match="key-generate"):
        JwtService(config)
