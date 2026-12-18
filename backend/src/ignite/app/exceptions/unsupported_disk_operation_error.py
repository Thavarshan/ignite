"""Unsupported disk operation exception.

This module implements the unsupported disk operation exception.
"""


class UnsupportedDiskOperationError(ValueError):
    """Raised when a disk cannot perform an operation, such as a local path.

    Attributes:
        disk: Name of the disk.
        operation: Operation the disk does not support.
    """

    def __init__(self, *, disk: str, operation: str) -> None:
        """Build the error for ``operation`` on ``disk``.

        Args:
            disk: Name of the disk.
            operation: Operation the disk does not support.
        """
        self.disk: str = disk
        self.operation: str = operation
        super().__init__(f"The disk {disk!r} does not support {operation}.")
