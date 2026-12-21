"""Tests for database URL construction."""

from sqlalchemy.engine import make_url

from ignite.database import build_database_url


def test_build_database_url_with_password() -> None:
    """Include credentials when a password is configured."""
    url = build_database_url(
        {
            "driver": "postgresql+psycopg",
            "username": "ignite",
            "password": "secret",
            "host": "localhost",
            "port": 5432,
            "database": "ignite",
        },
    )

    assert url == "postgresql+psycopg://ignite:secret@localhost:5432/ignite"


def test_build_database_url_without_password() -> None:
    """Omit the password separator when no password is configured."""
    url = build_database_url(
        {
            "driver": "postgresql+psycopg",
            "username": "ignite",
            "host": "localhost",
            "port": 5432,
            "database": "ignite",
        },
    )

    assert url == "postgresql+psycopg://ignite@localhost:5432/ignite"


def test_build_database_url_preserves_special_characters() -> None:
    """Round-trip credentials that contain URL-reserved characters."""
    url = build_database_url(
        {
            "driver": "postgresql+psycopg",
            "username": "user@example.com",
            "password": "p@ss word",
            "host": "localhost",
            "port": "5432",
            "database": "ignite",
        },
    )

    parsed = make_url(url)
    assert parsed.username == "user@example.com"
    assert parsed.password == "p@ss word"
    assert parsed.port == 5432
