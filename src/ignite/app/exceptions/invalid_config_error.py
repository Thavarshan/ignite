"""Invalid configuration error.

This module implements the error raised when a setting has an unsupported
value.
"""


class InvalidConfigError(ValueError):
    """Raised when a configuration value is not one of the supported choices.

    Attributes:
        key: Dotted configuration key with the unsupported value.
    """

    def __init__(self, *, key: str, reason: str) -> None:
        """Build the error for ``key``.

        Args:
            key: Dotted configuration key with the unsupported value.
            reason: Why the value is rejected.
        """
        self.key = key
        super().__init__(f"Invalid configuration {key}: {reason}")
