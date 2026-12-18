"""Shared validation rules.

This module implements the shared validation rules.
"""

from ignite.app.rules.email import EMAIL_PATTERN
from ignite.app.rules.password import (
    MAX_PASSWORD_BYTES,
    LoginPassword,
    NewPassword,
)

__all__ = [
    "EMAIL_PATTERN",
    "MAX_PASSWORD_BYTES",
    "LoginPassword",
    "NewPassword",
]
