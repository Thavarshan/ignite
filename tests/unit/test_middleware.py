"""Tests for HTTP middleware."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

import httpx
import pytest
from fastapi import FastAPI
from starlette.requests import Request
from starlette.responses import JSONResponse

from ignite.app.exceptions import TooManyRequestsError
from ignite.app.http.middleware.cors import CorsMiddleware
from ignite.app.http.middleware.defer_api_response import (
    DeferApiResponseMiddleware,
)
from ignite.app.http.middleware.force_json import (
    ForceJsonMiddleware,
    accepts_json,
    is_json_content_type,
)
from ignite.app.http.middleware.profiling import ProfilingMiddleware
from ignite.app.http.middleware.throttle import (
    client_address,
    throttle,
    throttle_invitations,
    throttle_writes,
)
from ignite.app.support.path import matches_path
from ignite.app.support.repository import Config
from tests.unit.fakes.asgi_stub import AsgiStub
from tests.unit.fakes.middleware_container import MiddlewareContainer

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession
    from starlette.types import Message, Receive, Scope, Send

    from ignite.app.http.middleware import MiddlewareClass


def build_app(
    middleware: MiddlewareClass,
    *,
    config: dict[str, Any] | None = None,
) -> FastAPI:
    """Build a small app wrapped in ``middleware``."""
    app = FastAPI()
    app.state.config = Config(config or {})

    @app.get("/ping")
    async def ping() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/echo")
    async def echo() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/docs")
    async def docs() -> dict[str, str]:
        return {"status": "docs"}

    @app.get("/timed")
    async def timed() -> JSONResponse:
        return JSONResponse(
            {"status": "ok"},
            headers={"Server-Timing": "db;dur=1"},
        )

    app.add_middleware(middleware)
    return app


async def request(
    app: FastAPI,
    method: str,
    path: str,
    **kwargs: Any,
) -> httpx.Response:
    """Send a request to ``app``."""
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        return await client.request(method, path, **kwargs)


def test_json_content_type() -> None:
    """Recognise JSON and JSON-derived media types."""
    assert is_json_content_type("application/json")
    assert is_json_content_type("application/json; charset=utf-8")
    assert is_json_content_type("application/vnd.api+json")
    assert not is_json_content_type("text/plain")


def test_matches_path_accepts_exact_and_nested_paths() -> None:
    """Match a prefix itself and any path below it."""
    assert matches_path("/v1/users", ["/v1"])
    assert matches_path("/v1", ["/v1"])
    assert matches_path("/v1/", ["/v1"])
    assert not matches_path("/v2/users", ["/v1"])
    assert not matches_path("/v1/users", [])


async def test_api_response_is_sent_after_inner_request_finishes() -> None:
    """Wait for request-scope cleanup before sending the API response."""
    app_finished = False
    sent: list[Message] = []

    async def inner(scope: Scope, receive: Receive, send: Send) -> None:
        nonlocal app_finished
        await send(
            {"type": "http.response.start", "status": 200, "headers": []},
        )
        await send({"type": "http.response.body", "body": b"{}"})
        app_finished = True

    async def capture(message: Message) -> None:
        assert app_finished
        sent.append(message)

    middleware = DeferApiResponseMiddleware(inner)
    await middleware(
        cast("Scope", {"type": "http", "path": "/v1/roles"}),
        cast("Receive", None),
        cast("Send", capture),
    )

    assert [message["type"] for message in sent] == [
        "http.response.start",
        "http.response.body",
    ]


async def test_non_api_response_is_passed_through() -> None:
    """Do not buffer responses outside the versioned API."""
    sent: list[Message] = []

    async def inner(scope: Scope, receive: Receive, send: Send) -> None:
        await send(
            {"type": "http.response.start", "status": 200, "headers": []},
        )
        await send({"type": "http.response.body", "body": b"ok"})

    async def capture(message: Message) -> None:
        sent.append(message)

    middleware = DeferApiResponseMiddleware(inner)
    await middleware(
        cast("Scope", {"type": "http", "path": "/health"}),
        cast("Receive", None),
        cast("Send", capture),
    )

    assert [message["type"] for message in sent] == [
        "http.response.start",
        "http.response.body",
    ]


async def test_streaming_response_is_not_buffered() -> None:
    """Stream SSE responses directly without waiting for request cleanup."""
    received_while_running: list[Message] = []
    app_finished = False

    async def inner(scope: Scope, receive: Receive, send: Send) -> None:
        nonlocal app_finished
        await send(
            {
                "type": "http.response.start",
                "status": 200,
                "headers": [(b"content-type", b"text/event-stream")],
            },
        )
        await send({"type": "http.response.body", "body": b"token-1"})
        assert len(received_while_running) == 2
        assert received_while_running[1]["body"] == b"token-1"
        app_finished = True

    async def capture(message: Message) -> None:
        if not app_finished:
            received_while_running.append(message)

    middleware = DeferApiResponseMiddleware(inner)
    await middleware(
        cast("Scope", {"type": "http", "path": "/v1/workflows/runs/stream"}),
        cast("Receive", None),
        cast("Send", capture),
    )

    assert app_finished


async def test_json_with_sse_accept_header_is_still_deferred() -> None:
    """Do not bypass buffering for JSON even if client requested SSE."""
    sent: list[Message] = []
    app_finished = False

    async def inner(scope: Scope, receive: Receive, send: Send) -> None:
        nonlocal app_finished
        await send(
            {
                "type": "http.response.start",
                "status": 200,
                "headers": [(b"content-type", b"application/json")],
            },
        )
        await send({"type": "http.response.body", "body": b'{"ok":true}'})
        app_finished = True

    async def capture(message: Message) -> None:
        assert app_finished
        sent.append(message)

    middleware = DeferApiResponseMiddleware(inner)
    await middleware(
        cast(
            "Scope",
            {
                "type": "http",
                "path": "/v1/channels",
                "headers": [(b"accept", b"text/event-stream")],
            },
        ),
        cast("Receive", None),
        cast("Send", capture),
    )

    assert len(sent) == 2


def test_accepts_json() -> None:
    """Recognise Accept headers that permit JSON responses."""
    assert accepts_json(None)
    assert accepts_json("*/*")
    assert accepts_json("application/json")
    assert accepts_json("application/vnd.api+json")
    assert accepts_json("text/html, application/json")
    assert not accepts_json("text/html")


async def test_cors_adds_headers() -> None:
    """Add CORS headers to ordinary responses."""
    app = build_app(
        CorsMiddleware,
        config={
            "http": {
                "cors": {
                    "allow_origins": ["https://example.com"],
                    "allow_methods": ["*"],
                    "allow_headers": ["*"],
                    "allow_credentials": False,
                    "expose_headers": [],
                    "max_age": 600,
                },
            },
        },
    )

    response = await request(
        app,
        "GET",
        "/ping",
        headers={"Origin": "https://example.com"},
    )

    assert response.status_code == 200
    assert (
        response.headers["access-control-allow-origin"] == "https://example.com"
    )


async def test_cors_handles_preflight() -> None:
    """Answer CORS preflight requests."""
    app = build_app(
        CorsMiddleware,
        config={
            "http": {
                "cors": {
                    "allow_origins": ["*"],
                    "allow_methods": ["*"],
                    "allow_headers": ["*"],
                    "allow_credentials": False,
                    "expose_headers": [],
                    "max_age": 600,
                },
            },
        },
    )

    response = await request(
        app,
        "OPTIONS",
        "/ping",
        headers={
            "Origin": "https://example.com",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "*"


async def test_cors_ignores_non_http_scopes() -> None:
    """Pass non-HTTP scopes straight through."""
    seen: list[str] = []

    def record(scope: Any, receive: Any, send: Any) -> None:
        seen.append(scope["type"])

    middleware = CorsMiddleware(AsgiStub(record))

    await middleware(
        cast("Scope", {"type": "lifespan"}),
        cast("Receive", None),
        cast("Send", None),
    )

    assert seen == ["lifespan"]


async def test_profiling_adds_timing_header() -> None:
    """Append a Server-Timing header to responses."""
    app = build_app(
        ProfilingMiddleware,
        config={
            "http": {
                "profiling": {
                    "enabled": True,
                    "header": "Server-Timing",
                    "slow_request_ms": 0,
                },
            },
        },
    )

    response = await request(app, "GET", "/timed")

    assert response.status_code == 200
    assert response.headers["server-timing"].startswith("db;dur=1, app;dur=")


async def test_profiling_can_be_disabled() -> None:
    """Skip the timing header when profiling is disabled."""
    app = build_app(
        ProfilingMiddleware,
        config={
            "http": {
                "profiling": {
                    "enabled": False,
                    "slow_request_ms": 500,
                    "header": "Server-Timing",
                },
            },
        },
    )

    response = await request(app, "GET", "/ping")

    assert "server-timing" not in response.headers


async def test_force_json_rejects_html_accept() -> None:
    """Reject requests asking for HTML pages."""
    app = build_app(ForceJsonMiddleware)

    response = await request(
        app,
        "GET",
        "/ping",
        headers={"Accept": "text/html"},
    )

    assert response.status_code == 406
    assert "application/json" in response.json()["message"]
    assert response.json()["code"] == "not_acceptable"


async def test_force_json_rejects_non_json_body() -> None:
    """Reject bodies that are not JSON."""
    app = build_app(ForceJsonMiddleware)

    response = await request(
        app,
        "POST",
        "/echo",
        content="hello",
        headers={"Content-Type": "text/plain"},
    )

    assert response.status_code == 415
    assert response.json()["code"] == "unsupported_media_type"


async def test_force_json_accepts_json_body() -> None:
    """Allow application/json request bodies."""
    app = build_app(ForceJsonMiddleware)

    response = await request(
        app,
        "POST",
        "/echo",
        json={"name": "Ada"},
    )

    assert response.status_code == 200


async def test_force_json_accepts_json_derived_body() -> None:
    """Allow structured JSON content types."""
    app = build_app(ForceJsonMiddleware)

    response = await request(
        app,
        "POST",
        "/echo",
        content="{}",
        headers={"Content-Type": "application/vnd.api+json"},
    )

    assert response.status_code == 200


async def test_force_json_ignores_docs() -> None:
    """Exempt documentation paths from JSON enforcement."""
    app = build_app(
        ForceJsonMiddleware,
        config={"http": {"json": {"ignore_paths": ["/docs"]}}},
    )

    response = await request(
        app,
        "GET",
        "/docs",
        headers={"Accept": "text/html"},
    )

    assert response.status_code == 200


async def test_force_json_skips_options() -> None:
    """Skip preflight requests."""
    app = build_app(ForceJsonMiddleware)

    response = await request(app, "OPTIONS", "/ping")

    assert response.status_code == 405


async def test_force_json_allows_bodyless_post() -> None:
    """Do not require a content type when there is no body."""
    app = build_app(ForceJsonMiddleware)

    response = await request(app, "POST", "/echo")

    assert response.status_code == 200


async def test_throttle_dependency_limits_requests(
    session: AsyncSession,
) -> None:
    """Raise once the configured limit is exceeded for a client."""
    app = FastAPI()
    app.state.config = Config(
        {
            "http": {
                "throttle": {"max_attempts": 2, "window_seconds": 60},
            },
        },
    )
    request = Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/v1/login",
            "headers": [],
            "client": ("1.2.3.4", 1234),
            "app": app,
        },
    )
    request.state.dishka_container = MiddlewareContainer(session)

    await throttle(request)
    await throttle(request)

    with pytest.raises(TooManyRequestsError):
        await throttle(request)


def _http_request(
    *,
    app: FastAPI | None = None,
    path: str = "/v1/login",
    method: str = "POST",
    headers: list[tuple[bytes, bytes]] | None = None,
    client: tuple[str, int] | None = ("1.2.3.4", 1234),
    route_path: str | None = None,
) -> Request:
    """Build a request, optionally matched to a route template."""
    scope: dict[str, Any] = {
        "type": "http",
        "method": method,
        "path": path,
        "headers": headers or [],
        "client": client,
        "app": app or FastAPI(),
    }
    if route_path is not None:
        scope["route"] = type("Route", (), {"path": route_path})()
    return Request(scope)


def _config(**http: Any) -> Config:
    """Build configuration with the given ``http`` settings."""
    return Config({"http": http})


def _forwarded(value: str) -> list[tuple[bytes, bytes]]:
    """Return headers carrying an ``X-Forwarded-For`` value."""
    return [(b"x-forwarded-for", value.encode())]


def test_client_address_ignores_forwarded_headers_by_default() -> None:
    """Use the socket address unless proxies are trusted."""
    request = _http_request(headers=_forwarded("9.9.9.9"))

    assert client_address(request, _config()) == "1.2.3.4"


@pytest.mark.parametrize(
    ("trusted_proxies", "header", "expected"),
    [
        (1, "6.6.6.6, 9.9.9.9", "9.9.9.9"),
        (1, "9.9.9.9", "9.9.9.9"),
        (2, "6.6.6.6, 9.9.9.9, 10.0.0.1", "9.9.9.9"),
        (2, "9.9.9.9", "1.2.3.4"),
        (1, "", "1.2.3.4"),
        (0, "9.9.9.9", "1.2.3.4"),
    ],
)
def test_client_address_takes_the_entry_trusted_proxies_added(
    trusted_proxies: int,
    header: str,
    expected: str,
) -> None:
    """Believe only the entries that trusted proxies added."""
    request = _http_request(headers=_forwarded(header))
    config = _config(trust_proxy=True, trusted_proxies=trusted_proxies)

    assert client_address(request, config) == expected


def test_client_address_cannot_be_spoofed_by_a_leading_entry() -> None:
    """Give a client no way to pick its own address with a forged header."""
    config = _config(trust_proxy=True, trusted_proxies=1)

    first = client_address(
        _http_request(headers=_forwarded("1.1.1.1, 8.8.8.8")), config
    )
    second = client_address(
        _http_request(headers=_forwarded("2.2.2.2, 8.8.8.8")), config
    )

    assert first == second == "8.8.8.8"


def test_client_address_joins_repeated_forwarded_headers() -> None:
    """Treat several header lines as one list, as proxies do."""
    request = _http_request(
        headers=[
            (b"x-forwarded-for", b"6.6.6.6"),
            (b"x-forwarded-for", b"9.9.9.9"),
        ],
    )

    assert (
        client_address(request, _config(trust_proxy=True, trusted_proxies=1))
        == "9.9.9.9"
    )


def test_client_address_without_a_socket_peer() -> None:
    """Fall back to a placeholder when there is no client address."""
    assert client_address(_http_request(client=None), _config()) == "unknown"


def _limited_app(section: str, attempts: int = 2) -> FastAPI:
    """Return an app limiting ``section`` to ``attempts`` per window."""
    app = FastAPI()
    app.state.config = Config(
        {
            "http": {
                "throttle": {
                    "max_attempts": attempts,
                    "window_seconds": 60,
                    section: {"max_attempts": attempts, "window_seconds": 60},
                },
            },
        },
    )
    return app


async def test_throttle_counts_one_route_template_across_identifiers(
    session: AsyncSession,
) -> None:
    """Share one counter between URLs that match the same route."""
    app = _limited_app("writes")
    container = MiddlewareContainer(session)

    for username in ("ada", "grace"):
        request = _http_request(
            app=app,
            method="PUT",
            path=f"/v1/users/{username}",
            route_path="/v1/users/{username}",
        )
        request.state.dishka_container = container
        await throttle(request)

    request = _http_request(
        app=app,
        method="PUT",
        path="/v1/users/linus",
        route_path="/v1/users/{username}",
    )
    request.state.dishka_container = container
    with pytest.raises(TooManyRequestsError):
        await throttle(request)


@pytest.mark.parametrize(
    ("dependency", "section"),
    [(throttle_writes, "writes"), (throttle_invitations, "invitations")],
)
async def test_per_user_throttles_limit_each_user_separately(
    session: AsyncSession,
    dependency: Any,
    section: str,
) -> None:
    """Count one user's changes apart from another user's."""
    app = _limited_app(section)
    container = MiddlewareContainer(session)

    def request_as(user_id: int) -> Request:
        request = _http_request(app=app, path="/v1/roles/1", method="PUT")
        request.state.dishka_container = container
        request.state.user = type("Actor", (), {"id": user_id})()
        return request

    await dependency(request_as(1))
    await dependency(request_as(1))
    await dependency(request_as(2))

    with pytest.raises(TooManyRequestsError):
        await dependency(request_as(1))


async def test_per_user_throttle_falls_back_to_the_client_address(
    session: AsyncSession,
) -> None:
    """Limit by address when no user has been authenticated."""
    app = _limited_app("writes")
    container = MiddlewareContainer(session)

    async def attempt() -> None:
        request = _http_request(app=app, method="PUT", path="/v1/roles/1")
        request.state.dishka_container = container
        await throttle_writes(request)

    await attempt()
    await attempt()
    with pytest.raises(TooManyRequestsError):
        await attempt()
