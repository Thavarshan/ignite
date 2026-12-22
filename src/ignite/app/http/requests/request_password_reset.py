"""Request password reset payload.

This module validates the email submitted to the public reset endpoint.
"""

from pydantic import Field

from ignite.app.http.requests.base import BaseRequest
from ignite.app.rules import EMAIL_PATTERN


class RequestPasswordResetRequest(BaseRequest):
    """Validated email address for a password reset request.

    The response remains generic regardless of whether the address exists.
    """

    email: str = Field(
        min_length=3,
        max_length=255,
        pattern=EMAIL_PATTERN,
    )
