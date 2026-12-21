"""Health controller.

This module implements the health controller.
"""

from fastapi import HTTPException, Request

from ignite.app.contracts.database_health import DatabaseHealth
from ignite.app.http.controllers.controller import Controller


class HealthController(Controller):
    """Report whether the application can serve requests.

    Readiness depends on the database answering a trivial query. The health
    routes are attached directly to the app, outside the dependency-injected
    route registry, so the check is resolved from the container on the request.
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
            health: DatabaseHealth = await request.app.state.container.get(
                DatabaseHealth,
            )
            await health.ping()
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail="Database unavailable.",
            ) from exc
        return {"status": "ok"}
