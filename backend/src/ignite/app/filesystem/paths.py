"""Path rules shared by every disk driver.

This module implements the path rules shared by every disk driver.
"""

from pathlib import PurePosixPath

from ignite.app.exceptions.invalid_path_error import InvalidPathError


def relative_path(path: str) -> PurePosixPath:
    """Return ``path`` as a relative POSIX path that stays under the root.

    Args:
        path: Path relative to a disk's root.

    Returns:
        The path, with no empty, absolute or traversing parts.

    Raises:
        InvalidPathError: ``path`` is empty, absolute, or contains ``..``.
    """
    candidate = PurePosixPath(path)
    if not path or candidate.is_absolute() or ".." in candidate.parts:
        raise InvalidPathError(path)
    if candidate == PurePosixPath("."):
        raise InvalidPathError(path)
    return candidate
