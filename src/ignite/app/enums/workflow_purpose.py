"""Supported AI workflow purposes.

This module defines persisted workflow purpose values.
"""

from enum import StrEnum


class WorkflowPurpose(StrEnum):
    """Operation a workflow run performs.

    Attributes:
        PROMPT: General-purpose prompt playground request.
        CLASSIFY: Categorize or label a supplied resource.
        DRAFT_REPLY: Draft a response to a support conversation.
        SUMMARIZE: Produce a concise summary.
        RETRIEVE_ANSWER: Answer a question using supplied context.
        AGENT_TASK: Perform a bounded agent task.
    """

    PROMPT = "prompt"
    CLASSIFY = "classify"
    DRAFT_REPLY = "draft_reply"
    SUMMARIZE = "summarize"
    RETRIEVE_ANSWER = "retrieve_answer"
    AGENT_TASK = "agent_task"
