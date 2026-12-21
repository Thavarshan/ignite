"""Disk URL unavailable exception.

This module implements the disk URL unavailable exception.
"""


class DiskUrlUnavailableError(ValueError):
    """Raised when a URL is requested for a disk that is not public.

    Attributes:
        disk: Name of the disk.
    """

    def __init__(self, disk: str) -> None:
        """Build the error for ``disk``.

        Args:
            disk: Name of the disk.
        """
        self.disk: str = disk
        super().__init__(f"The disk {disk!r} has no public URL.")
