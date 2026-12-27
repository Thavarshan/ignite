"""Safe error for a failed AI provider or workflow execution.

Provider diagnostics are deliberately excluded from this public exception.
"""

from ignite.app.exceptions.application_error import ApplicationError


class AIExecutionError(ApplicationError):
    """Represent an AI failure without exposing provider error details.

    The public message remains generic and stable.
    """

    status_code = 502
    code = "ai_execution_failed"

    def __init__(self) -> None:
        """Create the fixed, non-sensitive failure message.

        Provider exception details are not retained.
        """
        super().__init__("The AI request could not be completed.")
