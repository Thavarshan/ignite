"""S3 disk driver.

This module implements the S3 disk driver.
"""

import asyncio
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast
from urllib.parse import quote

from botocore.exceptions import ClientError

from ignite.app.exceptions.disk_url_unavailable_error import (
    DiskUrlUnavailableError,
)
from ignite.app.exceptions.unsupported_disk_operation_error import (
    UnsupportedDiskOperationError,
)
from ignite.app.filesystem.paths import relative_path

if TYPE_CHECKING:
    from collections.abc import Mapping

MISSING_ERROR_CODES = frozenset({"404", "NoSuchKey", "NotFound"})


class S3Disk:
    """Store files as objects in an S3 bucket.

    Calls to the AWS SDK run in a worker thread, so they never block the event
    loop.

    Attributes:
        name: Name of the disk, used in error messages.
        bucket: Name of the bucket that holds the files.
        client: Configured boto3 S3 client.
        base_url: URL that serves the bucket, or ``None`` for a private disk.
    """

    def __init__(
        self,
        *,
        name: str,
        bucket: str,
        client: Any,
        base_url: str | None,
    ) -> None:
        """Store the disk's name, bucket, client and public URL.

        Args:
            name: Name of the disk.
            bucket: Name of the bucket that holds the files.
            client: Configured boto3 S3 client.
            base_url: URL serving the bucket, or ``None`` for a private disk.
        """
        self.name: str = name
        self.bucket: str = bucket
        self.client: Any = client
        self.base_url: str | None = base_url

    async def put(self, path: str, contents: bytes | str) -> None:
        """Write ``contents`` to ``path``, creating folders as needed.

        Args:
            path: Path relative to the disk's root.
            contents: Bytes or text to store; text is stored as UTF-8.
        """
        body = (
            contents.encode("utf-8") if isinstance(contents, str) else contents
        )
        await asyncio.to_thread(
            self.client.put_object,
            Bucket=self.bucket,
            Key=self._key(path),
            Body=body,
        )

    async def get(self, path: str) -> bytes:
        """Return the bytes stored at ``path``.

        Args:
            path: Path relative to the disk's root.

        Returns:
            The stored bytes.

        Raises:
            FileNotFoundError: No object exists at ``path``.
        """
        try:
            response = await asyncio.to_thread(
                self.client.get_object,
                Bucket=self.bucket,
                Key=self._key(path),
            )
        except ClientError as error:
            if _is_missing(error):
                raise FileNotFoundError(path) from error
            raise
        data: bytes = await asyncio.to_thread(response["Body"].read)
        return data

    async def exists(self, path: str) -> bool:
        """Report whether an object exists at ``path``.

        Args:
            path: Path relative to the disk's root.

        Returns:
            Whether an object exists at ``path``.
        """
        try:
            await asyncio.to_thread(
                self.client.head_object,
                Bucket=self.bucket,
                Key=self._key(path),
            )
        except ClientError as error:
            if _is_missing(error):
                return False
            raise
        return True

    async def delete(self, path: str) -> bool:
        """Delete the object at ``path`` if it exists.

        Args:
            path: Path relative to the disk's root.

        Returns:
            Whether an object was deleted.
        """
        if not await self.exists(path):
            return False
        await asyncio.to_thread(
            self.client.delete_object,
            Bucket=self.bucket,
            Key=self._key(path),
        )
        return True

    def path(self, path: str) -> Path:
        """Refuse a local path, because objects are not stored on disk.

        Args:
            path: Path relative to the disk's root.

        Raises:
            UnsupportedDiskOperationError: Always, for an S3 disk.
        """
        del path
        raise UnsupportedDiskOperationError(
            disk=self.name, operation="local paths"
        )

    def url(self, path: str) -> str:
        """Return the public URL for ``path``.

        Args:
            path: Path relative to the disk's root.

        Returns:
            The URL the object is served from.

        Raises:
            DiskUrlUnavailableError: The disk has no configured URL.
        """
        if self.base_url is None:
            raise DiskUrlUnavailableError(self.name)
        return f"{self.base_url.rstrip('/')}/{quote(self._key(path))}"

    def _key(self, path: str) -> str:
        """Return the object key for ``path``, after checking it.

        Args:
            path: Path relative to the disk's root.

        Returns:
            The object key.
        """
        return relative_path(path).as_posix()


def _is_missing(error: ClientError) -> bool:
    """Report whether a client error means the object does not exist.

    Args:
        error: Error raised by the AWS SDK.

    Returns:
        Whether the error reports a missing object.
    """
    response = cast("Mapping[str, Mapping[str, object]]", error.response)
    return response.get("Error", {}).get("Code") in MISSING_ERROR_CODES
