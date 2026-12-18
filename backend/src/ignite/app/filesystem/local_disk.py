"""Local disk driver.

This module implements the local disk driver.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from urllib.parse import quote

from ignite.app.exceptions.disk_url_unavailable_error import (
    DiskUrlUnavailableError,
)
from ignite.app.exceptions.invalid_path_error import InvalidPathError

if TYPE_CHECKING:
    from pathlib import Path


class LocalDisk:
    """Store files in a folder on the local filesystem.

    Attributes:
        name: Name of the disk, used in error messages.
        root: Absolute folder that holds the disk's files.
        base_url: URL that serves the root, or ``None`` for a private disk.
    """

    def __init__(self, *, name: str, root: Path, base_url: str | None) -> None:
        """Store the disk's name, root folder and public URL.

        Args:
            name: Name of the disk.
            root: Absolute folder that holds the disk's files.
            base_url: URL that serves the root, or ``None`` for a private disk.
        """
        self.name: str = name
        self.root: Path = root
        self.base_url: str | None = base_url

    def put(self, path: str, contents: bytes | str) -> None:
        """Write ``contents`` to ``path``, creating folders as needed.

        Args:
            path: Path relative to the disk's root.
            contents: Bytes or text to store; text is stored as UTF-8.
        """
        target = self.path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        data = (
            contents.encode("utf-8") if isinstance(contents, str) else contents
        )
        target.write_bytes(data)

    def get(self, path: str) -> bytes:
        """Return the bytes stored at ``path``.

        Args:
            path: Path relative to the disk's root.

        Returns:
            The stored bytes.

        Raises:
            FileNotFoundError: No file exists at ``path``.
        """
        target = self.path(path)
        if not target.is_file():
            raise FileNotFoundError(path)
        return target.read_bytes()

    def exists(self, path: str) -> bool:
        """Report whether a file exists at ``path``.

        Args:
            path: Path relative to the disk's root.

        Returns:
            Whether a file exists at ``path``.
        """
        return self.path(path).is_file()

    def delete(self, path: str) -> bool:
        """Delete the file at ``path`` if it exists.

        Args:
            path: Path relative to the disk's root.

        Returns:
            Whether a file was deleted.
        """
        target = self.path(path)
        if not target.is_file():
            return False
        target.unlink()
        return True

    def path(self, path: str) -> Path:
        """Return the absolute filesystem path for ``path``.

        Args:
            path: Path relative to the disk's root.

        Returns:
            The absolute path on the local filesystem.

        Raises:
            InvalidPathError: ``path`` is empty or leaves the root.
        """
        target = (self.root / path).resolve()
        if (
            not path
            or target == self.root
            or not target.is_relative_to(self.root)
        ):
            raise InvalidPathError(path)
        return target

    def url(self, path: str) -> str:
        """Return the public URL for ``path``.

        Args:
            path: Path relative to the disk's root.

        Returns:
            The URL the file is served from.

        Raises:
            DiskUrlUnavailableError: The disk is private and has no URL.
        """
        if self.base_url is None:
            raise DiskUrlUnavailableError(self.name)
        self.path(path)
        return f"{self.base_url.rstrip('/')}/{quote(path)}"
