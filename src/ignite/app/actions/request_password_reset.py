"""Request password reset action.

This module rate-limits addresses before asking the user manager to queue mail.
"""

import hashlib
import math

from ignite.app.contracts.rate_limit import RateLimiter
from ignite.app.contracts.user_manager import UserManager
from ignite.app.exceptions.too_many_requests_error import TooManyRequestsError
from ignite.app.support.repository import Config


def password_reset_throttle_key(email: str) -> str:
    """Return a normalized, non-identifying key for email-based throttling.

    Args:
        email: Address supplied to the reset request.

    Returns:
        A stable throttle key that does not contain the email address.
    """
    digest = hashlib.sha256(email.strip().lower().encode()).hexdigest()
    return f"password-reset:{digest}"


class RequestPasswordResetAction:
    """Queue reset instructions and limit email-based reset attempts.

    Both known and unknown addresses pass through the same rate-limit logic.
    """

    def __init__(
        self,
        users: UserManager,
        limiter: RateLimiter,
        config: Config,
    ) -> None:
        """Store the user manager, rate limiter, and configuration.

        Args:
            users: Service that queues reset instructions for eligible users.
            limiter: Fixed-window rate limiter.
            config: Application settings for the per-email request limit.
        """
        self.users = users
        self.limiter = limiter
        self.config = config

    async def execute(self, *, email: str) -> None:
        """Rate-limit an address and queue a reset when it is eligible.

        Args:
            email: Email address supplied by the unauthenticated user.

        Raises:
            TooManyRequestsError: When the per-email limit has been reached.
        """
        key = password_reset_throttle_key(email)
        window = self.config.require_float(
            "http.throttle.password_reset.window_seconds",
        )
        allowed = await self.limiter.hit(
            key,
            self.config.require_int(
                "http.throttle.password_reset.max_attempts",
            ),
            window,
        )
        if not allowed:
            raise TooManyRequestsError(retry_after=math.ceil(window))
        await self.users.request_password_reset(email)
