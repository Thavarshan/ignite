"""Invalid storage path exception.

This module implements the invalid storage path exception.
"""


class InvalidPathError(ValueError):
    """Raised when a path would leave its disk's root directory.

    Attributes:
        path: The rejected path.
    """

    def __init__(self, path: str) -> None:
        """Build the error for ``path``.

        Args:
            path: The rejected path.
        """
        self.path: str = path
        super().__init__(f"The path {path!r} is not allowed on this disk.")
