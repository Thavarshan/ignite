"""Provider-independent embedding model contract.

This contract keeps provider SDK details out of application services.
"""

from typing import Protocol, runtime_checkable


@runtime_checkable
class EmbeddingModel(Protocol):
    """Create vectors for text without exposing provider SDK types.

    Implementations may be adapted from a supported provider's SDK.
    """

    async def embed_query(self, text: str) -> list[float]:
        """Return a vector for one search query.

        Args:
            text: Query text to encode.

        Returns:
            The embedding vector.
        """
        ...

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Return vectors for a batch of documents.

        Args:
            texts: Documents to encode.

        Returns:
            One embedding vector per input document.
        """
        ...
