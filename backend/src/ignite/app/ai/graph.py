"""LangGraph workflow graph.

This module implements the langGraph workflow graph.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, TypedDict

from langgraph.graph import END, START, StateGraph

if TYPE_CHECKING:
    from langgraph.graph.state import CompiledStateGraph

    from ignite.app.contracts.chat_model import ChatModel


class WorkflowState(TypedDict):
    """State passed between workflow graph nodes.

    Attributes:
        prompt: Prompt text sent to the model.
        response: Response.
    """

    prompt: str
    response: str


def build_workflow_graph(
    chat_model: ChatModel,
) -> CompiledStateGraph[WorkflowState, None, WorkflowState, WorkflowState]:
    """Build the single-node workflow graph backed by ``chat_model``.

    Args:
        chat_model: Chat model implementation.

    Returns:
        The single-node workflow graph backed by ``chat_model``.
    """

    async def respond(state: WorkflowState) -> dict[str, str]:
        """Complete the prompt with the chat model.

        Args:
            state: Workflow state supplied by the caller.

        Returns:
            The prompt with the chat model.
        """
        return {"response": await chat_model.complete(state["prompt"])}

    # LangGraph's published signatures are partially unknown to the type
    # checker, so the builder is referenced through ``Any``. The return type is
    # declared.
    builder: Any = StateGraph(WorkflowState)
    builder.add_node("respond", respond)
    builder.add_edge(START, "respond")
    builder.add_edge("respond", END)
    compiled: CompiledStateGraph[
        WorkflowState, None, WorkflowState, WorkflowState
    ]
    compiled = builder.compile()
    return compiled
