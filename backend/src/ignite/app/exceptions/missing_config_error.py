"""Missing configuration error.

This module implements the error raised when a required setting is absent.
"""


class MissingConfigError(KeyError):
    """Raised when a required configuration key has no value.

    Attributes:
        key: Dotted configuration key that has no value.
    """

    def __init__(self, key: str) -> None:
        """Build the error for ``key``.

        Args:
            key: Dotted configuration key that has no value.
        """
        self.key = key
        super().__init__(f"Missing required configuration: {key}")
