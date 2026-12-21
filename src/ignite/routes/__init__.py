"""Route registration.

Contains the ``Route`` facade used by the route files, plus the ``/v1``
router that mounts the versioned route definitions. Per-route middleware is
attached with the Laravel-style ``.middleware(...)`` chain, for example
``routes.get("/me", (AuthController, "me")).middleware(authenticate)``.
"""

from ignite.routes.route_registration import RouteRegistration
from ignite.routes.router import api_router

__all__ = ["RouteRegistration", "api_router"]
