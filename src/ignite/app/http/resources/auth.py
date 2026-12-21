"""Authentication resource.

This module implements the authentication resource.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel

from ignite.app.http.resources.user import UserResource

if TYPE_CHECKING:
    from ignite.app.auth.result import AuthResult


AUTH_SCHEME = "Bearer"


class AuthResource(BaseModel):
    """Serialised access token and the authenticated user.

    Attributes:
        token: Bearer token to verify.
        token_type: Token type.
        expires_in: Expires in.
        user: User record.
    """

    token: str
    token_type: str = AUTH_SCHEME
    expires_in: int
    user: UserResource

    @classmethod
    def from_result(cls, result: AuthResult) -> AuthResource:
        """Build a resource from an authentication result.

        Args:
            result: Auth result supplied by the caller.

        Returns:
            A resource from an authentication result.
        """
        return cls(
            token=result.token,
            expires_in=result.expires_in,
            user=UserResource.model_validate(result.user),
        )
