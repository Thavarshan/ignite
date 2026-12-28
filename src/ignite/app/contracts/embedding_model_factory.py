"""Provider-independent embedding factory contract.

Factories resolve catalog entries and return the application contract.
"""

from typing import Protocol, runtime_checkable

from ignite.app.contracts.embedding_model import EmbeddingModel


@runtime_checkable
class EmbeddingModelFactory(Protocol):
    """Create embeddings using a catalog model identifier.

    The factory selects entries marked with embedding capability.
    """

    def create(self, model: str) -> EmbeddingModel:
        """Return the embedding model identified in the catalog.

        Args:
            model: Catalog model identifier.

        Returns:
            An application-facing embedding model.
        """
        ...
