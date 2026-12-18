"""Storage manager.

This module implements the storage manager that resolves named disks.
"""

from pathlib import Path
from typing import Any

import boto3
from botocore.config import Config as BotoConfig

from ignite.app.contracts.filesystem import Disk
from ignite.app.exceptions.invalid_config_error import InvalidConfigError
from ignite.app.filesystem.local_disk import LocalDisk
from ignite.app.filesystem.s3_disk import S3Disk
from ignite.app.foundation.loader import PROJECT_ROOT
from ignite.app.support.repository import Config

# boto3 ships without type information, so the module is referenced through Any.
_SDK: Any = boto3


class Storage:
    """Resolve the configured disks, like Laravel's ``Storage`` facade.

    Disks are built on first use and then reused.

    Attributes:
        config: Application configuration.
    """

    def __init__(self, config: Config) -> None:
        """Store the configuration and start with no disks built.

        Args:
            config: Application configuration.
        """
        self.config: Config = config
        self._disks: dict[str, Disk] = {}

    def disk(self, name: str | None = None) -> Disk:
        """Return the disk called ``name``, or the default disk.

        Args:
            name: Name of a configured disk; the default disk when omitted.

        Returns:
            The disk.
        """
        resolved = name or self.config.require_str("filesystems.default")
        if resolved not in self._disks:
            self._disks[resolved] = self._build(resolved)
        return self._disks[resolved]

    def _build(self, name: str) -> Disk:
        """Build the disk configured as ``name``.

        Args:
            name: Name of a configured disk.

        Returns:
            The configured disk.

        Raises:
            InvalidConfigError: The disk is missing or uses an unknown driver.
        """
        key = f"filesystems.disks.{name}"
        if self.config.get(key) is None:
            raise InvalidConfigError(key=key, reason="is not configured.")
        driver = self.config.require_str(f"{key}.driver")
        base_url = self.config.get_str(f"{key}.url", "") or None
        if driver == "local":
            return LocalDisk(
                name=name,
                root=_resolve_root(self.config.require_str(f"{key}.root")),
                base_url=base_url,
            )
        if driver == "s3":
            return S3Disk(
                name=name,
                bucket=self.config.require_str(f"{key}.bucket"),
                client=self._s3_client(key),
                base_url=base_url,
            )
        raise InvalidConfigError(
            key=f"{key}.driver",
            reason="must be local or s3.",
        )

    def _s3_client(self, key: str) -> Any:
        """Build the boto3 S3 client for the disk configured at ``key``.

        Empty credentials fall back to the AWS default credential chain, the
        same way the AWS CLI does.

        Args:
            key: Dotted configuration key of the disk.

        Returns:
            A boto3 S3 client.
        """
        client: Any = _SDK.client(
            "s3",
            aws_access_key_id=_optional(self.config.get_str(f"{key}.key")),
            aws_secret_access_key=_optional(
                self.config.get_str(f"{key}.secret")
            ),
            region_name=_optional(self.config.get_str(f"{key}.region")),
            endpoint_url=_optional(self.config.get_str(f"{key}.endpoint")),
            config=BotoConfig(
                s3={
                    "addressing_style": (
                        "path"
                        if self.config.get_bool(
                            f"{key}.use_path_style_endpoint"
                        )
                        else "auto"
                    ),
                },
            ),
        )
        return client


def _optional(value: str) -> str | None:
    """Return ``value``, or ``None`` when it is empty.

    Args:
        value: Configured value.

    Returns:
        The value, or ``None`` when it is empty.
    """
    return value or None


def _resolve_root(value: str) -> Path:
    """Return the disk root, resolving relative roots from the backend.

    Args:
        value: Configured root, absolute or relative to the backend directory.

    Returns:
        The absolute root folder.
    """
    root = Path(value)
    return (root if root.is_absolute() else PROJECT_ROOT / root).resolve()
