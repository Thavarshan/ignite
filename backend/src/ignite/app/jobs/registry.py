"""Resolve queued job classes by their stored names.

This module implements the resolve queued job classes by their stored names.
"""

from importlib import import_module
from typing import Any

from ignite.app.exceptions.invalid_job_error import InvalidJobError
from ignite.app.jobs.job import Job


def resolve_job(path: str) -> type[Job]:
    """Return the job class named by ``path``.

    Args:
        path: Path to resolve.

    Returns:
        The job class named by ``path``.
    """
    module_name, separator, qualname = path.partition(":")
    if not separator or not module_name or not qualname:
        raise InvalidJobError(path)

    target: Any = import_module(module_name)
    for part in qualname.split("."):
        target = getattr(target, part, None)
        if target is None:
            raise InvalidJobError(path)

    if not isinstance(target, type) or not issubclass(target, Job):
        raise InvalidJobError(path)
    return target


def longest_job_timeout() -> float:
    """Return the longest timeout any job class declares.

    Returns:
        The longest timeout in seconds, or ``0.0`` when no job has one.
    """
    longest = 0.0
    pending: list[type[Job]] = [Job]
    while pending:
        current = pending.pop()
        for subclass in current.__subclasses__():
            pending.append(subclass)
            if subclass.timeout is not None:
                longest = max(longest, subclass.timeout)
    return longest
