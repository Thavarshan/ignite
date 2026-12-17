"""Declarative base.

This module implements the declarative base for ORM models.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for every ORM model.

    Models declare their columns on this shared declarative base, which the
    migrations and the test schema are generated from.
    """
