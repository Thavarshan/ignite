"""Local disk driver.

This module implements the local disk driver.
"""

import asyncio
from pathlib import Path
from urllib.parse import quote

from ignite.app.exceptions.disk_url_unavailable_error import (
    DiskUrlUnavailableError,
)
from ignite.app.exceptions.invalid_path_error import InvalidPathError
from ignite.app.filesystem.paths import relative_path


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

    async def put(self, path: str, contents: bytes | str) -> None:
        """Write ``contents`` to ``path``, creating folders as needed.

        Args:
            path: Path relative to the disk's root.
            contents: Bytes or text to store; text is stored as UTF-8.
        """
        await asyncio.to_thread(self._write, self.path(path), contents)

    async def get(self, path: str) -> bytes:
        """Return the bytes stored at ``path``.

        Args:
            path: Path relative to the disk's root.

        Returns:
            The stored bytes.

        Raises:
            FileNotFoundError: No file exists at ``path``.
        """
        return await asyncio.to_thread(self._read, self.path(path), path)

    async def exists(self, path: str) -> bool:
        """Report whether a file exists at ``path``.

        Args:
            path: Path relative to the disk's root.

        Returns:
            Whether a file exists at ``path``.
        """
        return await asyncio.to_thread(self.path(path).is_file)

    async def delete(self, path: str) -> bool:
        """Delete the file at ``path`` if it exists.

        Args:
            path: Path relative to the disk's root.

        Returns:
            Whether a file was deleted.
        """
        return await asyncio.to_thread(self._delete, self.path(path))

    def path(self, path: str) -> Path:
        """Return the absolute filesystem path for ``path``.

        Args:
            path: Path relative to the disk's root.

        Returns:
            The absolute path on the local filesystem.

        Raises:
            InvalidPathError: ``path`` is empty or leaves the root.
        """
        target = (self.root / relative_path(path)).resolve()
        if not target.is_relative_to(self.root):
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
        key = quote(relative_path(path).as_posix())
        return f"{self.base_url.rstrip('/')}/{key}"

    @staticmethod
    def _read(target: Path, path: str) -> bytes:
        """Return the bytes stored at ``target``.

        Args:
            target: Absolute path to read.
            path: Path relative to the disk's root, used in the error.

        Returns:
            The stored bytes.

        Raises:
            FileNotFoundError: No file exists at ``target``.
        """
        if not target.is_file():
            raise FileNotFoundError(path)
        return target.read_bytes()

    @staticmethod
    def _write(target: Path, contents: bytes | str) -> None:
        """Write ``contents`` to ``target``, creating its folder.

        Args:
            target: Absolute path to write.
            contents: Bytes or text to store.
        """
        target.parent.mkdir(parents=True, exist_ok=True)
        data = (
            contents.encode("utf-8") if isinstance(contents, str) else contents
        )
        target.write_bytes(data)

    @staticmethod
    def _delete(target: Path) -> bool:
        """Remove ``target`` if it is a file.

        Args:
            target: Absolute path to remove.

        Returns:
            Whether a file was removed.
        """
        if not target.is_file():
            return False
        target.unlink()
        return True
