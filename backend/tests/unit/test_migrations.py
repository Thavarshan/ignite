"""Tests for the Alembic environment and initial migration."""

from __future__ import annotations

import importlib
import logging.config
import sys
from typing import TYPE_CHECKING, Any

import alembic
import sqlalchemy.ext.asyncio as sa_asyncio

from ignite.database import Base
from tests.unit.fakes.fake_context import FakeContext
from tests.unit.fakes.fake_op import FakeOp
from tests.unit.fakes.migration_engine import MigrationEngine

if TYPE_CHECKING:
    from types import ModuleType

    import pytest

ENV_MODULE = "ignite.database.migrations.env"
MIGRATION_MODULE = (
    "ignite.database.migrations.versions."
    "20260101_000000_0001_create_users_table"
)
JOBS_MIGRATION_MODULE = (
    "ignite.database.migrations.versions.20261211_000000_0002_create_jobs_table"
)
TOKEN_VERSION_MIGRATION_MODULE = (
    "ignite.database.migrations.versions."
    "20261211_010000_0003_add_token_version_to_users_table"
)
FAILED_JOBS_MIGRATION_MODULE = (
    "ignite.database.migrations.versions."
    "20261211_010100_0004_create_failed_jobs_table"
)
WORKFLOW_RUNS_MIGRATION_MODULE = (
    "ignite.database.migrations.versions."
    "20261211_010200_0005_create_workflow_runs_table"
)
RATE_LIMITS_MIGRATION_MODULE = (
    "ignite.database.migrations.versions."
    "20261211_010300_0006_create_rate_limits_table"
)
CHANNELS_MIGRATION_MODULE = (
    "ignite.database.migrations.versions."
    "20261216_120000_0007_create_channels_table"
)
THREADS_MIGRATION_MODULE = (
    "ignite.database.migrations.versions."
    "20261216_120100_0008_create_threads_table"
)
REPLIES_MIGRATION_MODULE = (
    "ignite.database.migrations.versions."
    "20261216_120200_0009_create_replies_table"
)


def load_env(
    monkeypatch: pytest.MonkeyPatch,
    *,
    offline: bool,
    config_file_name: str | None = None,
) -> tuple[ModuleType, FakeContext, list[str]]:
    """Execute the Alembic environment against a fake context."""
    context = FakeContext(
        offline=offline,
        config_file_name=config_file_name,
    )
    events: list[str] = []
    monkeypatch.setattr(alembic, "context", context)

    def fake_create_engine(*args: Any, **kwargs: Any) -> MigrationEngine:
        return MigrationEngine()

    def fake_file_config(*args: Any, **kwargs: Any) -> None:
        events.append("fileConfig")

    monkeypatch.setattr(
        sa_asyncio,
        "create_async_engine",
        fake_create_engine,
    )
    monkeypatch.setattr(
        logging.config,
        "fileConfig",
        fake_file_config,
    )
    sys.modules.pop(ENV_MODULE, None)
    module = importlib.import_module(ENV_MODULE)
    return module, context, events


def test_env_runs_migrations_offline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Generate SQL without a database connection."""
    module, context, events = load_env(monkeypatch, offline=True)

    assert module.get_url().startswith("postgresql+psycopg://")
    assert module.target_metadata is Base.metadata
    assert context.runs == 1
    assert context.configured[0]["literal_binds"] is True
    assert events == []


def test_env_runs_migrations_online(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Run migrations through an async engine."""
    _, context, _ = load_env(monkeypatch, offline=False)

    assert context.runs == 1
    assert "connection" in context.configured[0]


def test_env_configures_logging_from_file(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Load logging configuration when an ini file is supplied."""
    _, _, events = load_env(
        monkeypatch,
        offline=True,
        config_file_name="alembic.ini",
    )

    assert events == ["fileConfig"]


def test_initial_migration_creates_and_drops_users(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Create the users table on upgrade and drop it on downgrade."""
    module = importlib.import_module(MIGRATION_MODULE)
    operation = FakeOp()
    monkeypatch.setattr(module, "op", operation)

    module.upgrade()
    module.downgrade()

    names = [call[0] for call in operation.calls]
    assert names == [
        "create_table",
        "create_index",
        "drop_index",
        "drop_table",
    ]
    assert operation.calls[0][1] == "users"


def test_jobs_migration_creates_and_drops_jobs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Create the jobs table on upgrade and drop it on downgrade."""
    module = importlib.import_module(JOBS_MIGRATION_MODULE)
    operation = FakeOp()
    monkeypatch.setattr(module, "op", operation)

    module.upgrade()
    module.downgrade()

    names = [call[0] for call in operation.calls]
    assert names == [
        "create_table",
        "create_index",
        "create_index",
        "drop_index",
        "drop_index",
        "drop_table",
    ]
    assert operation.calls[0][1] == "jobs"


def test_token_version_migration_adds_and_drops_column(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Add and drop the users token version column."""
    module = importlib.import_module(TOKEN_VERSION_MIGRATION_MODULE)
    operation = FakeOp()
    monkeypatch.setattr(module, "op", operation)

    module.upgrade()
    module.downgrade()

    names = [call[0] for call in operation.calls]
    assert names == ["add_column", "drop_column"]
    assert operation.calls[0][1] == "users"


def test_failed_jobs_migration_creates_and_drops_table(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Create and drop the failed jobs table."""
    module = importlib.import_module(FAILED_JOBS_MIGRATION_MODULE)
    operation = FakeOp()
    monkeypatch.setattr(module, "op", operation)

    module.upgrade()
    module.downgrade()

    names = [call[0] for call in operation.calls]
    assert names == ["create_table", "drop_table"]
    assert operation.calls[0][1] == "failed_jobs"


def test_workflow_runs_migration_creates_and_drops_table(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Create and drop the workflow runs table with its user index."""
    module = importlib.import_module(WORKFLOW_RUNS_MIGRATION_MODULE)
    operation = FakeOp()
    monkeypatch.setattr(module, "op", operation)

    module.upgrade()
    module.downgrade()

    names = [call[0] for call in operation.calls]
    assert names == [
        "create_table",
        "create_index",
        "drop_index",
        "drop_table",
    ]
    assert operation.calls[0][1] == "workflow_runs"


def test_rate_limits_migration_creates_and_drops_table(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Create and drop the rate limits table."""
    module = importlib.import_module(RATE_LIMITS_MIGRATION_MODULE)
    operation = FakeOp()
    monkeypatch.setattr(module, "op", operation)

    module.upgrade()
    module.downgrade()

    names = [call[0] for call in operation.calls]
    assert names == ["create_table", "drop_table"]
    assert operation.calls[0][1] == "rate_limits"


def test_channels_migration_creates_and_drops_table(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Create and drop the channels table with its indexes."""
    module = importlib.import_module(CHANNELS_MIGRATION_MODULE)
    operation = FakeOp()
    monkeypatch.setattr(module, "op", operation)

    module.upgrade()
    module.downgrade()

    names = [call[0] for call in operation.calls]
    assert names == [
        "create_table",
        "create_index",
        "create_index",
        "drop_index",
        "drop_index",
        "drop_table",
    ]
    assert operation.calls[0][1] == "channels"


def test_threads_migration_creates_and_drops_table(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Create and drop the threads table with its indexes."""
    module = importlib.import_module(THREADS_MIGRATION_MODULE)
    operation = FakeOp()
    monkeypatch.setattr(module, "op", operation)

    module.upgrade()
    module.downgrade()

    names = [call[0] for call in operation.calls]
    assert names == [
        "create_table",
        "create_index",
        "create_index",
        "create_index",
        "drop_index",
        "drop_index",
        "drop_index",
        "drop_table",
    ]
    assert operation.calls[0][1] == "threads"


def test_replies_migration_creates_and_drops_table(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Create and drop the replies table with its indexes."""
    module = importlib.import_module(REPLIES_MIGRATION_MODULE)
    operation = FakeOp()
    monkeypatch.setattr(module, "op", operation)

    module.upgrade()
    module.downgrade()

    names = [call[0] for call in operation.calls]
    assert names == [
        "create_table",
        "create_index",
        "create_index",
        "drop_index",
        "drop_index",
        "drop_table",
    ]
    assert operation.calls[0][1] == "replies"


def test_forum_migrations_form_ordered_chain() -> None:
    """Chain the forum migrations after rate limits in order."""
    channels = importlib.import_module(CHANNELS_MIGRATION_MODULE)
    threads = importlib.import_module(THREADS_MIGRATION_MODULE)
    replies = importlib.import_module(REPLIES_MIGRATION_MODULE)

    assert channels.revision == "0007"
    assert channels.down_revision == "0006"
    assert threads.revision == "0008"
    assert threads.down_revision == "0007"
    assert replies.revision == "0009"
    assert replies.down_revision == "0008"


def test_env_registers_every_model_for_autogenerate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Expose every model table to Alembic autogeneration and drift checks."""
    module, _, _ = load_env(monkeypatch, offline=True)

    assert {
        "channels",
        "failed_jobs",
        "jobs",
        "permissions",
        "rate_limits",
        "replies",
        "role_permission",
        "role_user",
        "roles",
        "threads",
        "users",
        "workflow_runs",
    } <= set(module.target_metadata.tables)
