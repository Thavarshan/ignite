"""Filesystem disk contract.

This module implements the filesystem disk contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from pathlib import Path


@runtime_checkable
class Disk(Protocol):
    """Read and write files below one root, locally or in a bucket.

    Every path is relative to the disk's root. Paths that would leave the root
    are rejected.
    """

    async def put(self, path: str, contents: bytes | str) -> None:
        """Write ``contents`` to ``path``, creating folders as needed.

        Args:
            path: Path relative to the disk's root.
            contents: Bytes or text to store; text is stored as UTF-8.
        """
        ...

    async def get(self, path: str) -> bytes:
        """Return the bytes stored at ``path``.

        Args:
            path: Path relative to the disk's root.

        Returns:
            The stored bytes.
        """
        ...

    async def exists(self, path: str) -> bool:
        """Report whether a file exists at ``path``.

        Args:
            path: Path relative to the disk's root.

        Returns:
            Whether a file exists at ``path``.
        """
        ...

    async def delete(self, path: str) -> bool:
        """Delete the file at ``path`` if it exists.

        Args:
            path: Path relative to the disk's root.

        Returns:
            Whether a file was deleted.
        """
        ...

    def path(self, path: str) -> Path:
        """Return the absolute filesystem path for ``path``.

        Args:
            path: Path relative to the disk's root.

        Returns:
            The absolute path on the local filesystem.
        """
        ...

    def url(self, path: str) -> str:
        """Return the public URL for ``path``.

        Args:
            path: Path relative to the disk's root.

        Returns:
            The URL the file is served from.
        """
        ...
