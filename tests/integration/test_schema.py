"""Integration tests that the migrations and the models describe one schema."""

from __future__ import annotations

from typing import TYPE_CHECKING

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext

from ignite.database import Base

if TYPE_CHECKING:
    from sqlalchemy.engine import Connection
    from sqlalchemy.ext.asyncio import AsyncEngine


def _differences(connection: Connection) -> list[str]:
    """Return one line per difference between the migrations and the models."""
    context = MigrationContext.configure(
        connection,
        opts={"compare_type": True, "compare_server_default": True},
    )
    return [
        _describe(item) for item in compare_metadata(context, Base.metadata)
    ]


def _describe(difference: object) -> str:
    """Return a short one-line description of one schema difference."""
    return str(difference)[:300]


async def test_migrations_produce_the_model_schema(engine: AsyncEngine) -> None:
    """Fail when a model change has no matching migration, or the reverse."""
    async with engine.connect() as connection:
        differences = await connection.run_sync(_differences)

    assert differences == []
