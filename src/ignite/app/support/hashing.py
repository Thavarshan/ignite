"""Password hashing helpers.

This module implements the password hashing helpers.
"""

import bcrypt

from ignite.app.contracts.hasher import Hasher
from ignite.app.rules.password import MAX_PASSWORD_BYTES


def hash_password(password: str) -> str:
    """Hash a plaintext password with bcrypt.

    Args:
        password: Password supplied by the caller.

    Returns:
        A plaintext password with bcrypt.
    """
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    """Check a plaintext password against a stored hash.

    Args:
        password: Password supplied by the caller.
        hashed: Hashed password value.

    Returns:
        A plaintext password against a stored hash. A password longer than
        bcrypt accepts can never match a stored hash, so it is a mismatch.
    """
    encoded = password.encode()
    if len(encoded) > MAX_PASSWORD_BYTES:
        return False
    return bcrypt.checkpw(encoded, hashed.encode())


class BcryptHasher(Hasher):
    """Bcrypt implementation of the hasher contract.

    Passwords are hashed with a per-hash salt and verified in constant time.
    """

    def hash(self, value: str) -> str:
        """Hash ``value`` with bcrypt.

        Args:
            value: Value to process.

        Returns:
            ``value`` with bcrypt.
        """
        return hash_password(value)

    def verify(self, value: str, hashed: str) -> bool:
        """Verify ``value`` against ``hashed``.

        Args:
            value: Value to process.
            hashed: Hashed password value.

        Returns:
            ``value`` against ``hashed``.
        """
        return verify_password(value, hashed)
