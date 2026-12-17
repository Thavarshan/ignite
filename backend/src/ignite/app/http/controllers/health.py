"""Health controller.

This module implements the health controller.
"""

from __future__ import annotations

from fastapi import HTTPException, Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from ignite.app.http.controllers.controller import Controller


class HealthController(Controller):
    """Report whether the application can serve requests.

    Readiness depends on the database answering a trivial query.
    """

    async def check(self, request: Request) -> dict[str, str]:
        """Report readiness by verifying database connectivity.

        Args:
            request: Incoming HTTP request.

        Returns:
            ``{"status": "ok"}`` when the database answers.

        Raises:
            HTTPException: With status 503 when the database is unavailable.
        """
        try:
            engine: AsyncEngine = await request.app.state.container.get(
                AsyncEngine,
            )
            async with engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail="Database unavailable.",
            ) from exc
        return {"status": "ok"}
