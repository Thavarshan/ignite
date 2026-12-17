"""API router.

This module implements the versioned API router under ``/v1``.
"""

from fastapi import APIRouter


def api_router() -> APIRouter:
    """Build the versioned API router under ``/v1``.

    Returns:
        The versioned API router under ``/v1``.
    """
    from ignite.routes.api.v1 import router as v1_router

    router = APIRouter()
    router.include_router(v1_router, prefix="/v1")
    return router
