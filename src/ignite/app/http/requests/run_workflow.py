"""Run workflow request payload.

This module implements the run workflow request payload.
"""

from pydantic import Field

from ignite.app.enums.workflow_purpose import WorkflowPurpose
from ignite.app.http.requests.base import BaseRequest


class RunWorkflowRequest(BaseRequest):
    """Validated payload for queueing a workflow run.

    Attributes:
        prompt: Prompt text sent to the model.
        model: Model name.
        purpose: Kind of workflow operation.
        input_data: Optional structured data associated with the prompt.
        ticket_id: Optional authorized support ticket context.
        prompt_version: Version of the prompt/template contract.
    """

    prompt: str
    model: str | None = Field(default=None, max_length=255)
    purpose: WorkflowPurpose = WorkflowPurpose.PROMPT
    input_data: dict[str, object] = Field(default_factory=dict)
    ticket_id: int | None = Field(default=None, gt=0)
    prompt_version: str = Field(default="1", min_length=1, max_length=64)
