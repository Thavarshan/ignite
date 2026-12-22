"""Tests for load-test seeding, the console command, and CLI wiring."""

# pyright: reportPrivateUsage=false

from __future__ import annotations

import random
import sys
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

import pytest
from sqlalchemy import func, select

from ignite import __main__ as entry
from ignite.app.models.channel import Channel
from ignite.app.models.reply import Reply
from ignite.app.models.role import Role, role_user
from ignite.app.models.thread import Thread
from ignite.app.models.user import User
from ignite.app.support.repository import Config
from ignite.database.seeders import load_test
from ignite.database.seeders.load_test import (
    LoadTestSeeder,
    moment,
    purge_load_test,
    seed_load_test,
)
from ignite.routes.console.commands import _seed_load, seed_load

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

    from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession


async def _count(session: AsyncSession, model: Any) -> int:
    """Return the number of rows in ``model``'s table."""
    result = await session.scalar(select(func.count()).select_from(model))
    return int(result or 0)


def test_moment_stays_within_requested_window() -> None:
    """Choose timestamps inside the configured history window."""
    rng = random.Random(7)  # noqa: S311
    value = moment(rng)
    now = datetime.now(UTC)
    assert now - timedelta(days=load_test.HISTORY_DAYS) <= value <= now

    after = now + timedelta(seconds=5)
    bounded = moment(rng, after)
    assert bounded >= after
    assert bounded <= after + timedelta(seconds=1)


async def test_seed_load_test_inserts_related_records_and_purges(
    engine: AsyncEngine,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Seed a small data set, assign roles, and remove it again."""
    session.add(
        Role(
            name="User",
            slug="user",
            description="Default role",
        ),
    )
    session.add(
        User(
            name="Existing Load User",
            username="load-existing",
            email="loadtest-existing@example.com",
            password="hashed",
        ),
    )
    await session.commit()
    monkeypatch.setattr(load_test, "BATCH", 1)

    assigned = await seed_load_test(
        engine,
        users=2,
        channels=2,
        threads=3,
        replies=4,
        seed=11,
    )

    assert assigned is True
    users = (await session.scalars(select(User))).all()
    assert len(users) == 3
    seeded = [
        user for user in users if user.email != "loadtest-existing@example.com"
    ]
    assert len(seeded) == 2
    assert all(user.email.startswith("loadtest-") for user in seeded)
    assert len({user.username for user in seeded}) == 2
    assert await _count(session, Channel) == 2
    assert await _count(session, Thread) == 3
    assert await _count(session, Reply) == 4
    role_users = await session.scalar(
        select(func.count()).select_from(role_user),
    )
    assert role_users == 2

    removed = await purge_load_test(engine)
    await session.commit()

    assert removed == 3
    for model in (Reply, Thread, Channel, User):
        assert await _count(session, model) == 0


async def test_seed_load_test_reports_missing_default_role(
    engine: AsyncEngine,
) -> None:
    """Warn when the default ``user`` role has not been seeded."""
    assigned = await seed_load_test(
        engine,
        users=1,
        channels=1,
        threads=1,
        replies=1,
        seed=5,
    )
    assert assigned is False


async def test_default_load_test_seeder_is_repeatable_and_local_only(
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Ensure the default load dataset is seeded once in local development."""
    session.add(Role(name="User", slug="user"))
    await session.flush()
    monkeypatch.setattr(load_test, "DEFAULT_LOAD_USERS", 3)
    monkeypatch.setattr(load_test, "DEFAULT_LOAD_CHANNELS", 2)
    monkeypatch.setattr(load_test, "DEFAULT_LOAD_THREADS", 4)
    monkeypatch.setattr(load_test, "DEFAULT_LOAD_REPLIES", 2)
    seeder = LoadTestSeeder(
        Config({"app": {"env": "local"}}),
        session,
    )

    await seeder.run()
    await seeder.run()

    assert await _count(session, User) == 3
    assert await _count(session, Channel) == 2
    assert await _count(session, Thread) == 4
    assert await _count(session, Reply) == 2

    monkeypatch.setattr(load_test, "DEFAULT_LOAD_USERS", 5)
    monkeypatch.setattr(load_test, "DEFAULT_LOAD_CHANNELS", 3)
    monkeypatch.setattr(load_test, "DEFAULT_LOAD_THREADS", 6)
    monkeypatch.setattr(load_test, "DEFAULT_LOAD_REPLIES", 4)

    await seeder.run()

    assert await _count(session, User) == 5
    assert await _count(session, Channel) == 3
    assert await _count(session, Thread) == 6
    assert await _count(session, Reply) == 4


async def test_default_load_test_seeder_refuses_non_local(
    session: AsyncSession,
) -> None:
    """Keep the large default fixture restricted to local development."""
    seeder = LoadTestSeeder(
        Config({"app": {"env": "production"}}),
        session,
    )

    with pytest.raises(RuntimeError, match="APP_ENV=local"):
        await seeder.run()


def test_seed_load_wrapper_runs_async_command(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Run the async load-test command with parsed options."""
    calls: list[dict[str, Any]] = []

    async def fake_seed(**kwargs: Any) -> None:
        calls.append(kwargs)

    monkeypatch.setattr(
        "ignite.routes.console.commands._seed_load",
        fake_seed,
    )
    seed_load(
        users=2,
        channels=1,
        threads=3,
        replies=4,
        seed=9,
        purge=False,
    )
    assert calls == [
        {
            "users": 2,
            "channels": 1,
            "threads": 3,
            "replies": 4,
            "seed": 9,
            "purge": False,
        },
    ]


class _FakeContainer:
    """Minimal container for load-test command tests."""

    def __init__(self, config: Config, engine: object) -> None:
        """Store the configuration and database engine sentinel."""
        self.config = config
        self.engine = engine
        self.closed = False

    async def get(self, dependency: type[Any]) -> Any:
        """Return configuration or engine for the requested dependency."""
        if dependency is Config:
            return self.config
        return self.engine

    async def close(self) -> None:
        """Record that the container was closed."""
        self.closed = True


async def test_seed_load_command_inserts_and_reports_success(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Run the seeder and print the seeded totals."""
    container = _FakeContainer(
        Config({"app": {"env": "local"}}),
        object(),
    )
    calls: list[dict[str, Any]] = []

    async def fake_seed(engine: object, **kwargs: Any) -> bool:
        calls.append(kwargs)
        return True

    monkeypatch.setattr(
        "ignite.routes.console.commands.console_container",
        lambda: _container_context(container),
    )
    monkeypatch.setattr(
        "ignite.database.seeders.load_test.seed_load_test",
        fake_seed,
    )

    await _seed_load(
        users=2,
        channels=1,
        threads=3,
        replies=4,
        seed=9,
        purge=False,
    )

    assert container.closed
    assert calls == [
        {
            "users": 2,
            "channels": 1,
            "threads": 3,
            "replies": 4,
            "seed": 9,
        },
    ]
    assert "Seeded 2 users" in capsys.readouterr().out


async def test_seed_load_command_notes_missing_role(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Print guidance when the user role is missing."""
    container = _FakeContainer(
        Config({"app": {"env": "local"}}),
        object(),
    )

    async def fake_seed(engine: object, **kwargs: Any) -> bool:
        return False

    monkeypatch.setattr(
        "ignite.routes.console.commands.console_container",
        lambda: _container_context(container),
    )
    monkeypatch.setattr(
        "ignite.database.seeders.load_test.seed_load_test",
        fake_seed,
    )

    await _seed_load(
        users=1,
        channels=1,
        threads=1,
        replies=1,
        seed=1,
        purge=False,
    )

    assert "rbac-seed" in capsys.readouterr().out


async def test_seed_load_command_purges_rows(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Purge previously seeded users and print the removed count."""
    container = _FakeContainer(
        Config({"app": {"env": "local"}}),
        object(),
    )

    async def fake_purge(engine: object) -> int:
        return 4

    monkeypatch.setattr(
        "ignite.routes.console.commands.console_container",
        lambda: _container_context(container),
    )
    monkeypatch.setattr(
        "ignite.database.seeders.load_test.purge_load_test",
        fake_purge,
    )

    await _seed_load(
        users=1,
        channels=1,
        threads=1,
        replies=1,
        seed=1,
        purge=True,
    )

    assert "Removed 4 load-test user(s)" in capsys.readouterr().out


async def test_seed_load_refuses_outside_local(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Refuse to seed load-test data when APP_ENV is not local."""
    container = _FakeContainer(
        Config({"app": {"env": "production"}}),
        object(),
    )
    monkeypatch.setattr(
        "ignite.routes.console.commands.console_container",
        lambda: _container_context(container),
    )
    with pytest.raises(SystemExit, match="unless APP_ENV=local"):
        await _seed_load(
            users=1,
            channels=1,
            threads=1,
            replies=1,
            seed=1,
            purge=False,
        )


@asynccontextmanager
async def _container_context(container: Any) -> AsyncGenerator[Any]:
    """Yield a fake container and close it when the context exits."""
    try:
        yield container
    finally:
        await container.close()


def test_main_dispatches_seed_load(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Parse load-test options and dispatch the command."""
    calls: list[dict[str, Any]] = []

    def fake_seed(**kwargs: Any) -> None:
        calls.append(kwargs)

    monkeypatch.setattr(entry, "seed_load", fake_seed)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "ignite",
            "db:seed-load",
            "--users",
            "2",
            "--channels",
            "3",
            "--threads",
            "4",
            "--replies",
            "5",
            "--seed",
            "6",
            "--purge",
        ],
    )

    entry.main()

    assert calls == [
        {
            "users": 2,
            "channels": 3,
            "threads": 4,
            "replies": 5,
            "seed": 6,
            "purge": True,
        },
    ]
