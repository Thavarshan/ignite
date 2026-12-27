"""Tests for console commands."""

# White-box tests exercise console command internals directly.

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from ignite.app.foundation.loader import load_config
from ignite.app.repositories.rate_limit import SqlRateLimitRepository
from ignite.app.support.repository import Config
from ignite.database.seeders.demo_data import DemoDataSeeder
from ignite.database.seeders.rbac import RbacSeeder
from ignite.routes.console import COMMANDS, queue_work
from ignite.routes.console.commands import (
    about,
    ai_prune,
    alembic_config,
    clear_queue,
    clear_throttle,
    key_generate,
    migrate,
    migrate_refresh,
    migrate_rollback,
    queue_clear,
    queue_status,
    rbac_seed,
    report_queue_status,
    seed,
    seed_database,
    seed_demo,
    seed_demo_database,
    work_queue,
)

if TYPE_CHECKING:
    from pathlib import Path


def test_about_prints_application_information(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Print the application name and environment."""
    about()

    assert capsys.readouterr().out.strip() == "Ignite (local)"


def test_commands_are_registered() -> None:
    """Expose every console command by name."""
    assert set(COMMANDS) == {
        "about",
        "key:generate",
        "migrate",
        "migrate:refresh",
        "migrate:rollback",
        "db:seed",
        "db:seed-demo",
        "rbac:seed",
        "queue:status",
        "queue:clear",
        "throttle:clear",
        "outbox:relay",
        "ai:prune",
    }


def test_ai_prune_reports_removed_records(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Run the retention command and report its cleanup count."""

    async def prune() -> int:
        return 3

    monkeypatch.setattr("ignite.routes.console.commands.prune_ai_data", prune)

    ai_prune()

    assert capsys.readouterr().out.strip() == (
        "Deleted 3 expired AI workflow records."
    )


def test_key_generate_writes_an_application_key(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Generate a key and store it in the environment file."""
    env_file = tmp_path / ".env"
    env_file.write_text("APP_NAME=Ignite\nAPP_KEY=\n", encoding="utf-8")
    monkeypatch.setattr("ignite.routes.console.commands.ENV_FILE", env_file)

    key_generate()

    content = env_file.read_text(encoding="utf-8")
    assert "APP_NAME=Ignite" in content
    assert "APP_KEY=base64:" in content
    assert "successfully" in capsys.readouterr().out


def test_alembic_config_points_at_packaged_migrations() -> None:
    """Build the Alembic configuration from the packaged migrations."""
    config = alembic_config()

    script_location = config.get_main_option("script_location")
    assert script_location is not None
    assert script_location.endswith("migrations")
    assert config.config_file_name is None


def test_migrate_runs_upgrade(monkeypatch: pytest.MonkeyPatch) -> None:
    """Run migrations to the latest revision."""
    calls: list[tuple[Any, str]] = []

    def fake_upgrade(config: Any, revision: str) -> None:
        calls.append((config, revision))

    def fake_config() -> str:
        return "config"

    monkeypatch.setattr("alembic.command.upgrade", fake_upgrade)
    monkeypatch.setattr(
        "ignite.routes.console.commands.alembic_config", fake_config
    )

    migrate()

    assert calls == [("config", "head")]


def test_migrate_rollback_runs_downgrade(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Roll back a single migration."""
    calls: list[tuple[Any, str]] = []

    def fake_downgrade(config: Any, revision: str) -> None:
        calls.append((config, revision))

    def fake_config() -> str:
        return "config"

    monkeypatch.setattr("alembic.command.downgrade", fake_downgrade)
    monkeypatch.setattr(
        "ignite.routes.console.commands.alembic_config", fake_config
    )

    migrate_rollback()

    assert calls == [("config", "-1")]


def test_migrate_refresh_downgrades_then_upgrades(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Rebuild the schema from base in a local environment."""
    calls: list[tuple[str, Any, str]] = []

    def fake_downgrade(config: Any, revision: str) -> None:
        calls.append(("downgrade", config, revision))

    def fake_upgrade(config: Any, revision: str) -> None:
        calls.append(("upgrade", config, revision))

    monkeypatch.setattr("alembic.command.downgrade", fake_downgrade)
    monkeypatch.setattr("alembic.command.upgrade", fake_upgrade)
    monkeypatch.setattr(
        "ignite.routes.console.commands.alembic_config",
        lambda: "config",
    )
    monkeypatch.setattr(
        "ignite.routes.console.commands.load_config",
        lambda: Config({"app": {"env": "local"}}),
    )

    migrate_refresh()

    assert calls == [
        ("downgrade", "config", "base"),
        ("upgrade", "config", "head"),
    ]
    assert "refreshed successfully" in capsys.readouterr().out


def test_migrate_refresh_refuses_non_local_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Refuse to erase non-local database data."""
    monkeypatch.setattr(
        "ignite.routes.console.commands.load_config",
        lambda: Config({"app": {"env": "production"}}),
    )

    with pytest.raises(RuntimeError, match="APP_ENV=local"):
        migrate_refresh()


def test_seed_reports_success(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Report a completed database seed."""

    async def fake_seed() -> None:
        return None

    monkeypatch.setattr(
        "ignite.routes.console.commands.seed_database", fake_seed
    )

    seed()

    assert "completed successfully" in capsys.readouterr().out


def test_seed_demo_reports_success(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Report a completed demo-only seed."""

    async def fake_seed() -> None:
        return None

    monkeypatch.setattr(
        "ignite.routes.console.commands.seed_demo_database",
        fake_seed,
    )

    seed_demo()

    assert "Demo database seeding completed successfully" in (
        capsys.readouterr().out
    )


def test_rbac_seed_reports_success(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Report a completed RBAC seed."""

    async def fake_seed() -> None:
        return None

    monkeypatch.setattr("ignite.routes.console.commands.seed_rbac", fake_seed)

    rbac_seed()

    assert "completed successfully" in capsys.readouterr().out


async def test_seed_runs_database_seeder(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Resolve and run the database seeder through the container."""
    events: list[str] = []

    class FakeSeeder:
        async def run(self) -> None:
            events.append("ran")

    class FakeRequest:
        async def __aenter__(self) -> FakeRequest:
            return self

        async def __aexit__(
            self,
            _exc_type: object,
            exc: object,
            _traceback: object,
        ) -> None:
            return None

        async def get(self, dependency: type[Any]) -> FakeSeeder:
            return FakeSeeder()

    class FakeContainer:
        def __call__(self) -> FakeRequest:
            return FakeRequest()

        async def close(self) -> None:
            events.append("closed")

    monkeypatch.setattr(
        "ignite.bootstrap.create_container",
        lambda: FakeContainer(),
    )

    await seed_database()

    assert events == ["ran", "closed"]


@pytest.mark.parametrize("environment", ["local", "production"])
async def test_seed_demo_runs_only_in_local_environment(
    monkeypatch: pytest.MonkeyPatch,
    environment: str,
) -> None:
    """Seed the small demo dataset without invoking the load-test seeder."""
    events: list[str] = []
    config = Config({"app": {"env": environment}})

    class FakeSeeder:
        def __init__(self, name: str) -> None:
            self.name = name

        async def run(self) -> None:
            events.append(self.name)

    dependencies: dict[type[Any], Any] = {
        Config: config,
        RbacSeeder: FakeSeeder("rbac"),
        DemoDataSeeder: FakeSeeder("demo"),
    }

    class FakeRequest:
        async def __aenter__(self) -> FakeRequest:
            return self

        async def __aexit__(
            self,
            _exc_type: object,
            exc: object,
            _traceback: object,
        ) -> None:
            return None

        async def get(self, dependency: type[Any]) -> Any:
            return dependencies[dependency]

    class FakeContainer:
        def __call__(self) -> FakeRequest:
            return FakeRequest()

        async def close(self) -> None:
            events.append("closed")

    monkeypatch.setattr(
        "ignite.bootstrap.create_container",
        lambda: FakeContainer(),
    )

    if environment == "local":
        await seed_demo_database()
        assert events == ["rbac", "demo", "closed"]
    else:
        with pytest.raises(SystemExit, match="APP_ENV=local"):
            await seed_demo_database()
        assert events == ["closed"]


def test_queue_work_delegates_to_asyncio(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Run the queue worker with parsed options."""
    calls: list[dict[str, Any]] = []

    async def fake_work(**kwargs: Any) -> None:
        calls.append(kwargs)

    monkeypatch.setattr(
        "ignite.routes.console.commands.work_queue",
        fake_work,
    )

    queue_work(queue="mail", concurrency=2, once=True)

    assert calls == [{"queue": "mail", "concurrency": 2, "once": True}]


async def test_queue_work_resolves_and_runs_the_worker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Resolve the worker from the container and shut it down."""
    events: list[tuple[str, Any]] = []

    class FakeWorker:
        async def work(
            self,
            *,
            queues: tuple[str, ...] | None,
            concurrency: int | None,
            once: bool,
        ) -> None:
            events.append(("work", (queues, concurrency, once)))

    class FakeContainer:
        async def get(self, dependency: type[Any]) -> Any:
            if dependency is Config:
                return load_config()
            return FakeWorker()

        async def close(self) -> None:
            events.append(("close", None))

    monkeypatch.setattr(
        "ignite.bootstrap.create_container",
        lambda: FakeContainer(),
    )

    await work_queue(queue="mail", concurrency=2, once=True)

    assert events == [
        ("work", (("mail",), 2, True)),
        ("close", None),
    ]


def test_queue_status_delegates_to_asyncio(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Run the status command through asyncio."""
    calls: list[str] = []

    async def fake_status() -> None:
        calls.append("status")

    monkeypatch.setattr(
        "ignite.routes.console.commands.report_queue_status",
        fake_status,
    )

    queue_status()

    assert calls == ["status"]


async def test_queue_status_prints_the_pending_count(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Read the queue size and print it."""

    class FakeQueue:
        async def size(self) -> int:
            return 3

        async def failed_size(self) -> int:
            return 1

    class FakeContainer:
        async def get(self, dependency: type[Any]) -> FakeQueue:
            return FakeQueue()

        async def close(self) -> None:
            return None

    monkeypatch.setattr(
        "ignite.bootstrap.create_container",
        lambda: FakeContainer(),
    )

    await report_queue_status()

    assert capsys.readouterr().out.strip() == (
        "Pending jobs: 3\nFailed jobs: 1"
    )


async def test_throttle_clear_removes_counters_and_prints(
    engine: AsyncEngine,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Remove the rate limit counters and print how many were removed."""
    repository = SqlRateLimitRepository(session)
    assert await repository.hit("throttle-clear", 1, 60.0)
    assert not await repository.hit("throttle-clear", 1, 60.0)
    await session.commit()

    class FakeContainer:
        async def get(self, dependency: type[Any]) -> AsyncEngine:
            assert dependency is AsyncEngine
            return engine

        async def close(self) -> None:
            return None

    monkeypatch.setattr(
        "ignite.bootstrap.create_container",
        lambda: FakeContainer(),
    )

    await clear_throttle()

    assert re.fullmatch(
        r"Cleared \d+ rate limit counter\(s\)\.",
        capsys.readouterr().out.strip(),
    )
    assert await repository.hit("throttle-clear", 1, 60.0)


def test_queue_clear_delegates_to_asyncio(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Run the clear command through asyncio."""
    calls: list[str] = []

    async def fake_clear() -> None:
        calls.append("clear")

    monkeypatch.setattr(
        "ignite.routes.console.commands.clear_queue",
        fake_clear,
    )

    queue_clear()

    assert calls == ["clear"]


async def test_queue_clear_prints_the_removed_count(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Clear the queue and print the removed count."""

    class FakeQueue:
        async def clear(self) -> int:
            return 2

    class FakeContainer:
        async def get(self, dependency: type[Any]) -> FakeQueue:
            return FakeQueue()

        async def close(self) -> None:
            return None

    monkeypatch.setattr(
        "ignite.bootstrap.create_container",
        lambda: FakeContainer(),
    )

    await clear_queue()

    assert capsys.readouterr().out.strip() == "Removed 2 job(s)."
