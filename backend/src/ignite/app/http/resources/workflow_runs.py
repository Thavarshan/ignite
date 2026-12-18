"""Workflow run collection resource.

This module implements the workflow run collection resource.
"""

from pydantic import BaseModel

from ignite.app.http.resources.workflow_run import WorkflowRunResource


class WorkflowRunsResource(BaseModel):
    """Serialised collection of workflow runs.

    Attributes:
        data: Workflow run records.
    """

    data: list[WorkflowRunResource]
