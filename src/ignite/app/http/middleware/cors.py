"""CORS middleware.

Wraps Starlette's CORS implementation and reads its options from
``config/http.yaml`` so origins can be changed without touching code.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

from starlette.middleware.cors import CORSMiddleware

if TYPE_CHECKING:
    from starlette.types import ASGIApp, Receive, Scope, Send


class CorsMiddleware:
    """Apply CORS headers using the configured policy.

    Attributes:
        app: Application instance.
    """

    def __init__(self, app: ASGIApp) -> None:
        """Store the wrapped application.

        Args:
            app: Application instance.
        """
        self.app = app
        self._cors: CORSMiddleware | None = None

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        """Delegate HTTP requests to the configured CORS middleware."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        if self._cors is None:
            self._cors = CORSMiddleware(self.app, **self._options(scope))
        await self._cors(scope, receive, send)

    @staticmethod
    def _options(scope: Scope) -> dict[str, Any]:
        """Read CORS options from the application configuration.

        Origins may be a YAML list or a comma-separated string, so that
        ``CORS_ALLOW_ORIGINS`` can set them from the environment.
        """
        config = scope["app"].state.config
        return {
            "allow_origins": _origins(
                config.require("http.cors.allow_origins")
            ),
            "allow_methods": list(config.require("http.cors.allow_methods")),
            "allow_headers": list(config.require("http.cors.allow_headers")),
            "expose_headers": list(config.require("http.cors.expose_headers")),
            "allow_credentials": config.require_bool(
                "http.cors.allow_credentials"
            ),
            "max_age": config.require_int("http.cors.max_age"),
        }


def _origins(value: object) -> list[str]:
    """Return the allowed origins from a list or a comma-separated string.

    Args:
        value: Configured origins.

    Returns:
        The origins, without surrounding whitespace or empty entries.
    """
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    return [str(item) for item in cast("list[object]", value)]
