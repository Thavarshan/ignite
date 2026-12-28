"""Adapter from LangChain embeddings to the application contract.

This module hides provider SDK types from application services.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.contracts.embedding_model import EmbeddingModel

if TYPE_CHECKING:
    from langchain_core.embeddings import Embeddings


class LangChainEmbeddingModel(EmbeddingModel):
    """Expose only asynchronous embedding operations to application code.

    The underlying implementation is supplied by a registered provider.
    """

    def __init__(self, model: Embeddings) -> None:
        """Store the provider-independent LangChain embedding interface.

        Args:
            model: LangChain embedding implementation to adapt.
        """
        self._model = model

    async def embed_query(self, text: str) -> list[float]:
        """Return a vector for one search query.

        Args:
            text: Query text to encode.

        Returns:
            The query embedding vector.
        """
        return await self._model.aembed_query(text)

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Return vectors for a batch of documents.

        Args:
            texts: Document texts to encode.

        Returns:
            An embedding vector for each document.
        """
        return await self._model.aembed_documents(texts)
