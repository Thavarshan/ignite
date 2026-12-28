"""Invalid workflow run lifecycle transition.

This module defines the safe conflict response for invalid transitions.
"""

from ignite.app.exceptions.application_error import ApplicationError


class InvalidWorkflowRunTransitionError(ApplicationError):
    """Reject a run lifecycle transition that is not allowed.

    The exception exposes only the public state and requested operation.
    """

    status_code = 409
    code = "invalid_workflow_run_transition"

    def __init__(self, status: str, operation: str) -> None:
        """Build a safe conflict error.

        Args:
            status: Current persisted status.
            operation: Requested transition operation.
        """
        super().__init__(
            f"A workflow run in '{status}' status cannot be {operation}.",
        )
