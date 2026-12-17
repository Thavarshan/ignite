"""Model collection resource.

This module implements the model collection resource.
"""

from pydantic import BaseModel

from ignite.app.http.resources.model import ModelResource


class ModelsResource(BaseModel):
    """Serialised model catalog.

    Attributes:
        default: Value used when no value is supplied.
        data: Catalog entries.
    """

    default: str | None = None
    data: list[ModelResource]
