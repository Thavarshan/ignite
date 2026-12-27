"""Structured-output chat model contract.

Provider-specific output parsing remains behind the model adapter.
"""

from typing import Protocol, TypeVar, runtime_checkable

from pydantic import BaseModel

TModel = TypeVar("TModel", bound=BaseModel)


@runtime_checkable
class StructuredChatModel(Protocol):
    """Return validated Pydantic data from a chat completion.

    Returned objects conform to the caller-supplied schema.
    """

    async def complete_structured(
        self,
        prompt: str,
        schema: type[TModel],
    ) -> TModel:
        """Complete a prompt and validate its response against ``schema``.

        Args:
            prompt: Text sent as untrusted user input.
            schema: Pydantic model used to validate the result.

        Returns:
            The validated structured result.
        """
        ...
