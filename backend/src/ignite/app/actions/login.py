"""Login user action.

This module implements the login user action.
"""

import hashlib
import math

from ignite.app.auth.result import AuthResult
from ignite.app.contracts.authenticator import (
    Authenticator,
)
from ignite.app.contracts.rate_limit import RateLimiter
from ignite.app.exceptions.too_many_requests_error import (
    TooManyRequestsError,
)
from ignite.app.support.repository import Config


def login_throttle_key(email: str) -> str:
    """Return the rate limit key for failed logins to one account.

    The email is normalised, so case and spacing cannot be used to dodge the
    limit, and hashed, so the key stays short and holds no personal data.

    Args:
        email: Email address the login is for.

    Returns:
        The key for the account.
    """
    digest = hashlib.sha256(email.strip().lower().encode()).hexdigest()
    return f"login-account:{digest}"


class LoginUserAction:
    """Authenticate a user from credentials supplied by any delivery layer.

    Failed attempts are limited per account on top of the per-client limit,
    so spreading guesses over many addresses does not help. A successful
    login clears the account's counter, so only failures add up.

    Attributes:
        auth: Authentication configuration.
        limiter: Rate limiter holding the failed-attempt counters.
        config: Application configuration.
    """

    def __init__(
        self,
        auth: Authenticator,
        limiter: RateLimiter,
        config: Config,
    ) -> None:
        """Store the authenticator, rate limiter and configuration.

        Args:
            auth: Authentication configuration.
            limiter: Rate limiter holding the failed-attempt counters.
            config: Application configuration.
        """
        self.auth: Authenticator = auth
        self.limiter: RateLimiter = limiter
        self.config: Config = config

    async def execute(self, *, email: str, password: str) -> AuthResult:
        """Authenticate and return the user with an access token.

        Args:
            email: Email address.
            password: Password supplied by the caller.

        Returns:
            The user with an access token.

        Raises:
            TooManyRequestsError: When the account has had too many failed
                attempts recently.
        """
        key = login_throttle_key(email)
        window = self.config.require_float(
            "http.throttle.login_account.window_seconds",
        )
        allowed = await self.limiter.hit(
            key,
            self.config.require_int(
                "http.throttle.login_account.max_attempts",
            ),
            window,
        )
        if not allowed:
            raise TooManyRequestsError(retry_after=math.ceil(window))
        result = await self.auth.login(email=email, password=password)
        await self.limiter.clear(key)
        return result
