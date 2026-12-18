"""Logging service provider.

This module implements the logging service provider.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING

import structlog
from dishka import Provider

from ignite.app.foundation.loader import PROJECT_ROOT

if TYPE_CHECKING:
    from ignite.app.support.repository import Config

DEFAULT_LOG_PATH = "storage/logs/ignite.log"


class LoggingServiceProvider(Provider):
    """Apply structured logging configuration at container creation.

    The structured logging configuration at container creation is applied.
    """

    @staticmethod
    def configure(config: Config) -> None:
        """Configure the standard library and ``structlog``.

        Logs go to the console and to the log file. When the file cannot be
        opened, for example in a read-only container, logging continues on
        the console and a warning says why.

        Args:
            config: Application configuration.
        """
        level_name = config.require_str("logging.level").upper()
        level = logging.getLevelNamesMapping().get(level_name, logging.INFO)
        json_output = config.get_bool("logging.json")
        path = _log_path(config.get_str("logging.path", DEFAULT_LOG_PATH))

        shared: list[structlog.types.Processor] = [
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
        ]
        structlog.configure(
            processors=[
                *shared,
                structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
            ],
            wrapper_class=structlog.make_filtering_bound_logger(level),
            logger_factory=structlog.stdlib.LoggerFactory(),
            cache_logger_on_first_use=False,
        )

        handlers: list[logging.Handler] = [
            _formatted(
                logging.StreamHandler(),
                json_output=json_output,
                plain=False,
                shared=shared,
            ),
        ]
        file_error: OSError | None = None
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            handlers.append(
                _formatted(
                    logging.FileHandler(path, encoding="utf-8"),
                    json_output=json_output,
                    plain=True,
                    shared=shared,
                ),
            )
        except OSError as error:
            file_error = error

        logging.basicConfig(level=level, handlers=handlers, force=True)
        if file_error is not None:
            structlog.get_logger(__name__).warning(
                "log_file_unavailable",
                path=str(path),
                error=str(file_error),
            )


def _log_path(value: str) -> Path:
    """Return the log file path, resolving relative paths from the backend.

    Args:
        value: Configured path, absolute or relative to the backend directory.

    Returns:
        The path of the log file.
    """
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


def _formatted(
    handler: logging.Handler,
    *,
    json_output: bool,
    plain: bool,
    shared: list[structlog.types.Processor],
) -> logging.Handler:
    """Give ``handler`` the structlog renderer for its destination.

    Args:
        handler: Handler that writes the log records.
        json_output: Whether to render JSON instead of the console format.
        plain: Whether to leave out terminal colours.
        shared: Processors applied to records from other libraries too.

    Returns:
        The handler, with its formatter set. Tracebacks never include local
        variables, which can hold passwords and tokens.
    """
    processors: list[structlog.types.Processor] = [
        structlog.stdlib.ProcessorFormatter.remove_processors_meta,
    ]
    if json_output:
        processors.append(structlog.processors.format_exc_info)
        processors.append(structlog.processors.JSONRenderer())
    elif plain:
        processors.append(
            structlog.dev.ConsoleRenderer(
                colors=False,
                exception_formatter=structlog.dev.plain_traceback,
            ),
        )
    else:
        processors.append(
            structlog.dev.ConsoleRenderer(
                exception_formatter=structlog.dev.plain_traceback,
            ),
        )
    handler.setFormatter(
        structlog.stdlib.ProcessorFormatter(
            processors=processors,
            foreign_pre_chain=shared,
        ),
    )
    return handler
