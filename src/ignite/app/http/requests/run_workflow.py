"""Run workflow request payload.

This module implements the run workflow request payload.
"""

from pydantic import Field

from ignite.app.http.requests.base import BaseRequest


class RunWorkflowRequest(BaseRequest):
    """Validated payload for queueing a workflow run.

    Attributes:
        prompt: Prompt text sent to the model.
        model: Model name.
    """

    prompt: str = Field(min_length=1, max_length=4000)
    model: str | None = Field(default=None, max_length=255)
