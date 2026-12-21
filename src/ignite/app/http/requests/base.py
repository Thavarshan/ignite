"""Base HTTP request payload.

This module implements the base HTTP request payload.
"""

from pydantic import BaseModel, ConfigDict


class BaseRequest(BaseModel):
    """Base request payload that rejects unknown JSON fields.

    Request models inherit this class to reject fields outside their
    declared schema.
    """

    model_config = ConfigDict(extra="forbid")
