"""Typed state passed through an AI workflow graph.

Nodes share this structure while composing the workflow execution.
"""

from typing import TypedDict


class WorkflowState(TypedDict):
    """State passed between workflow graph nodes.

    The fields hold the original prompt and the generated response.
    """

    prompt: str
    response: str
