"""Tests for password hashing."""

from ignite.app.support.hashing import hash_password, verify_password


def test_hash_and_verify_password() -> None:
    """Hash a password and verify only the matching plaintext."""
    hashed = hash_password("password123")

    assert hashed != "password123"
    assert verify_password("password123", hashed)
    assert not verify_password("wrong-password", hashed)


def test_verify_password_treats_oversized_input_as_a_mismatch() -> None:
    """Never raise for a password longer than bcrypt accepts."""
    hashed = hash_password("password123")

    assert not verify_password("a" * 100, hashed)
    assert not verify_password("😀" * 30, hashed)


def test_password_of_exactly_72_bytes_round_trips() -> None:
    """Hash and verify a password at the bcrypt byte limit."""
    password = "a" * 72

    assert verify_password(password, hash_password(password))
