"""Defer API responses until request-scoped dependencies have closed.

This middleware ensures clients do not observe a successful API response
before request-scoped transaction cleanup has completed.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from starlette.types import ASGIApp, Message, Receive, Scope, Send


class DeferApiResponseMiddleware:
    """Buffer versioned API responses until the request scope is finalized.

    Request-scoped database sessions commit when Dishka closes the request
    container. Holding API response messages until the inner ASGI app returns
    ensures clients cannot start a follow-up request before that commit.
    """

    def __init__(self, app: ASGIApp) -> None:
        """Store the wrapped ASGI application.

        Args:
            app: The ASGI application to wrap.
        """
        self.app = app

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        """Defer ``/v1`` responses until the request completes."""
        path = scope.get("path", "")
        if scope["type"] != "http" or not (
            path == "/v1" or path.startswith("/v1/")
        ):
            await self.app(scope, receive, send)
            return

        messages: list[Message] = []

        async def buffer(message: Message) -> None:
            """Collect response messages until the request scope closes.

            Args:
                message: A response message emitted by the inner ASGI app.
            """
            messages.append(message)

        await self.app(scope, receive, buffer)
        for message in messages:
            await send(message)
