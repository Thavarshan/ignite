"""Password validation rules shared by HTTP request payloads.

bcrypt only accepts passwords of up to 72 bytes and raises beyond that, so the
limit is enforced in bytes, not characters, before a password reaches the
hasher.
"""

from typing import Annotated

from pydantic import AfterValidator, Field
from pydantic_core import PydanticCustomError

MAX_PASSWORD_BYTES = 72
MIN_NEW_PASSWORD_LENGTH = 8


def within_bcrypt_limit(value: str) -> str:
    """Reject a password longer than bcrypt can hash.

    Args:
        value: Password supplied by the caller.

    Returns:
        The password, unchanged.

    Raises:
        PydanticCustomError: When the password is over 72 bytes in UTF-8.
    """
    if len(value.encode()) > MAX_PASSWORD_BYTES:
        error_type = "password_too_long"
        raise PydanticCustomError(
            error_type,
            "Password must be at most {limit} bytes.",
            {"limit": MAX_PASSWORD_BYTES},
        )
    return value


NewPassword = Annotated[
    str,
    Field(
        min_length=MIN_NEW_PASSWORD_LENGTH,
        max_length=MAX_PASSWORD_BYTES,
    ),
    AfterValidator(within_bcrypt_limit),
]

LoginPassword = Annotated[
    str,
    Field(min_length=1, max_length=MAX_PASSWORD_BYTES),
    AfterValidator(within_bcrypt_limit),
]
