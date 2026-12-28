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
    Streaming and event-stream responses bypass buffering to deliver tokens
    and chunks incrementally.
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
        """Defer standard ``/v1`` responses until the request completes."""
        path = scope.get("path", "")
        if scope["type"] != "http" or not (
            path == "/v1" or path.startswith("/v1/")
        ):
            await self.app(scope, receive, send)
            return

        messages: list[Message] = []
        streaming = False

        async def buffer(message: Message) -> None:
            """Collect response messages unless the response is streaming.

            Args:
                message: A response message emitted by the inner ASGI app.
            """
            nonlocal streaming
            if not streaming and message.get("type") == "http.response.start":
                streaming = _is_streaming_response(message)
            if streaming:
                for pending in messages:
                    await send(pending)
                messages.clear()
                await send(message)
            else:
                messages.append(message)

        await self.app(scope, receive, buffer)
        if not streaming:
            for message in messages:
                await send(message)


def _is_streaming_response(message: Message) -> bool:
    """Return whether response headers indicate an incremental stream."""
    headers: list[tuple[bytes, bytes]] = message.get("headers", [])
    for name, value in headers:
        if name.lower() == b"content-type":
            lower_value = value.lower()
            if (
                b"text/event-stream" in lower_value
                or b"application/x-ndjson" in lower_value
            ):
                return True
    return False
