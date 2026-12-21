"""JSON Web Token helpers.

This module implements the jSON Web Token helpers.
"""

from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

from ignite.app.contracts.token_service import TokenService
from ignite.app.exceptions import InvalidTokenError
from ignite.app.support.repository import Config

# PyJWT's published signatures are partially unknown to the type checker, so the
# module is referenced through ``Any``. Each call below is declared at its use.
_pyjwt: Any = jwt


class JwtService(TokenService):
    """Issue and verify JSON Web Tokens using the configured guard.

    Attributes:
        config: Application configuration.
    """

    def __init__(self, config: Config) -> None:
        """Read the active JWT guard from ``config``.

        Args:
            config: Application configuration.
        """
        guard_name = config.require_str("auth.default")
        guard: Mapping[str, Any] = config.section(f"auth.guards.{guard_name}")
        self.secret: str = str(config.get("app.key", "") or "")
        self.algorithm: str = str(guard.get("algorithm", "HS256"))
        self.ttl: int = int(guard.get("ttl", 3600))
        self.issuer: str = str(guard.get("issuer", "ignite"))
        if not self.secret:
            message = (
                "The application key is not configured. "
                "Run `make key-generate` first."
            )
            raise RuntimeError(message)

    def encode(self, user_id: int, version: int = 0) -> tuple[str, int]:
        """Create a token for ``user_id`` and return it with its lifetime.

        Args:
            user_id: Identifier of the user.
            version: Schema or API version.

        Returns:
            A token for ``user_id`` and return it with its lifetime.
        """
        issued_at = datetime.now(UTC)
        expires_at = issued_at + timedelta(seconds=self.ttl)
        payload = {
            "sub": str(user_id),
            "ver": version,
            "iat": int(issued_at.timestamp()),
            "exp": int(expires_at.timestamp()),
            "iss": self.issuer,
        }
        token: str = _pyjwt.encode(
            payload, self.secret, algorithm=self.algorithm
        )
        return token, self.ttl

    def decode(self, token: str) -> Mapping[str, Any]:
        """Decode ``token``, raising when it is invalid or expired.

        Args:
            token: Bearer token to verify.

        Returns:
            ``token``, raising when it is invalid or expired.
        """
        try:
            claims: dict[str, Any] = _pyjwt.decode(
                token,
                self.secret,
                algorithms=[self.algorithm],
                issuer=self.issuer,
            )
        except jwt.InvalidTokenError as exc:
            raise InvalidTokenError from exc
        return claims
