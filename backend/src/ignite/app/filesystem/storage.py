"""Storage manager.

This module implements the storage manager that resolves named disks.
"""

from pathlib import Path

from ignite.app.contracts.filesystem import Disk
from ignite.app.exceptions.invalid_config_error import InvalidConfigError
from ignite.app.filesystem.local_disk import LocalDisk
from ignite.app.foundation.loader import PROJECT_ROOT
from ignite.app.support.repository import Config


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
            InvalidConfigError: The disk is missing or uses another driver.
        """
        key = f"filesystems.disks.{name}"
        if self.config.get(key) is None:
            raise InvalidConfigError(key=key, reason="is not configured.")
        driver = self.config.require_str(f"{key}.driver")
        if driver != "local":
            raise InvalidConfigError(
                key=f"{key}.driver", reason="must be local."
            )
        base_url = self.config.get_str(f"{key}.url", "") or None
        return LocalDisk(
            name=name,
            root=_resolve_root(self.config.require_str(f"{key}.root")),
            base_url=base_url,
        )


def _resolve_root(value: str) -> Path:
    """Return the disk root, resolving relative roots from the backend.

    Args:
        value: Configured root, absolute or relative to the backend directory.

    Returns:
        The absolute root folder.
    """
    root = Path(value)
    return (root if root.is_absolute() else PROJECT_ROOT / root).resolve()
