"""Tests for the logging service provider."""

import asyncio
import json
import logging
from pathlib import Path

import pytest
import structlog

from ignite.app.foundation.loader import PROJECT_ROOT
from ignite.app.providers.logging import LoggingServiceProvider
from ignite.app.support.repository import Config
from ignite.bootstrap import create_container


def _flush_handlers() -> None:
    for handler in logging.getLogger().handlers:
        handler.flush()


def test_configure_writes_json_lines_to_the_log_file(tmp_path: Path) -> None:
    """Write structured JSON records to the log file when configured."""
    path = tmp_path / "logs" / "ignite.log"
    LoggingServiceProvider.configure(
        Config(
            {
                "logging": {
                    "level": "DEBUG",
                    "json": True,
                    "path": str(path),
                },
            },
        ),
    )

    structlog.get_logger("test").info("json_event", user_id=7)
    _flush_handlers()

    record = json.loads(path.read_text(encoding="utf-8").splitlines()[-1])
    assert record["event"] == "json_event"
    assert record["user_id"] == 7
    assert record["level"] == "info"


def test_configure_writes_plain_console_lines_to_the_log_file(
    tmp_path: Path,
) -> None:
    """Write readable lines without terminal colour codes to the file."""
    path = tmp_path / "ignite.log"
    LoggingServiceProvider.configure(
        Config(
            {
                "logging": {
                    "level": "not-a-level",
                    "json": False,
                    "path": str(path),
                }
            }
        ),
    )

    structlog.get_logger("test").warning("console_event", reason="demo")
    _flush_handlers()

    line = path.read_text(encoding="utf-8").splitlines()[-1]
    assert "console_event" in line
    assert "reason" in line
    assert "\x1b[" not in line


def test_configure_resolves_relative_paths_from_the_project_root(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Resolve a relative log path from the repository root."""
    written: list[Path] = []

    def fake_formatted(
        handler: logging.Handler, **_: object
    ) -> logging.Handler:
        return handler

    def fake_file_handler(filename: Path, **_: object) -> logging.Handler:
        written.append(Path(filename))
        return logging.NullHandler()

    monkeypatch.setattr(
        "ignite.app.providers.logging._formatted",
        fake_formatted,
    )
    monkeypatch.setattr(logging, "FileHandler", fake_file_handler)

    LoggingServiceProvider.configure(
        Config({"logging": {"level": "INFO", "json": False}}),
    )

    assert written == [PROJECT_ROOT / "storage" / "logs" / "ignite.log"]


def test_configure_keeps_console_logging_when_the_file_is_unavailable(
    tmp_path: Path,
) -> None:
    """Fall back to the console when the log directory cannot be created."""
    blocker = tmp_path / "not-a-directory"
    blocker.write_text("file", encoding="utf-8")
    LoggingServiceProvider.configure(
        Config(
            {
                "logging": {
                    "level": "INFO",
                    "json": False,
                    "path": str(blocker / "ignite.log"),
                },
            },
        ),
    )

    assert all(
        not isinstance(handler, logging.FileHandler)
        for handler in logging.getLogger().handlers
    )


def test_create_container_configures_logging(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Configure logging when the container is created."""
    configured: list[Config] = []
    monkeypatch.setattr(
        LoggingServiceProvider,
        "configure",
        staticmethod(configured.append),
    )

    container = create_container()
    asyncio.run(container.close())

    assert len(configured) == 1


SECRET = "s3cret-value-that-must-not-be-logged"


def _fail_with_secret_in_locals() -> None:
    """Raise from a frame whose local variables hold a credential."""
    password = SECRET
    token = f"Bearer {SECRET}"
    message = "boom"
    assert password
    assert token
    raise ValueError(message)


@pytest.mark.parametrize("json_output", [False, True])
def test_exception_logs_never_include_local_variables(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    json_output: bool,
) -> None:
    """Keep credentials in local variables out of console and file logs."""
    path = tmp_path / "ignite.log"
    LoggingServiceProvider.configure(
        Config(
            {
                "logging": {
                    "level": "INFO",
                    "json": json_output,
                    "path": str(path),
                },
            },
        ),
    )

    try:
        _fail_with_secret_in_locals()
    except ValueError:
        structlog.get_logger("test").exception("request_failed")
    _flush_handlers()

    console = capsys.readouterr()
    logged = console.out + console.err + path.read_text(encoding="utf-8")
    assert "request_failed" in logged
    assert "ValueError" in logged
    assert "_fail_with_secret_in_locals" in logged
    assert SECRET not in logged
