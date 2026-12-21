"""Security response headers middleware.

This module implements the browser security headers added to every response.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from starlette.middleware.base import BaseHTTPMiddleware

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from starlette.requests import Request
    from starlette.responses import Response

REFERRER_POLICY = "strict-origin-when-cross-origin"
PERMISSIONS_POLICY = "camera=(), microphone=(), geolocation=(), payment=()"


def content_security_policy(api_url: str, production: bool) -> str:
    """Build the Content-Security-Policy for the web application.

    Args:
        api_url: API URL whose origin the browser may call.
        production: Whether to use the strict production policy.

    Returns:
        The Content-Security-Policy header value.
    """
    scripts = ["'self'", "'unsafe-inline'"]
    if not production:
        scripts.append("'unsafe-eval'")
    connect = ["'self'"]
    api_origin = origin_from_url(api_url)
    if api_origin:
        connect.append(api_origin)
    if not production:
        connect.extend(("ws:", "wss:"))
    directives = [
        "default-src 'self'",
        f"script-src {' '.join(scripts)}",
        "style-src 'self' 'unsafe-inline'",
        "img-src 'self' data: blob:",
        "font-src 'self' data:",
        f"connect-src {' '.join(connect)}",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors 'none'",
    ]
    if production:
        directives.append("upgrade-insecure-requests")
    return "; ".join(directives)


def security_headers(api_url: str, production: bool) -> dict[str, str]:
    """Return every security header to send with a response.

    Args:
        api_url: API URL whose origin the browser may call.
        production: Whether to include production-only headers.

    Returns:
        Header names mapped to their values.
    """
    headers = {
        "Content-Security-Policy": content_security_policy(
            api_url=api_url,
            production=production,
        ),
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": REFERRER_POLICY,
        "Permissions-Policy": PERMISSIONS_POLICY,
    }
    if production:
        headers["Strict-Transport-Security"] = (
            "max-age=63072000; includeSubDomains"
        )
    return headers


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add the application's security headers to every HTTP response.

    The middleware mirrors the browser policy used by the Vite SPA and
    applies production-only HSTS and CSP upgrades.
    """

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        """Call the application and attach security headers.

        Args:
            request: Incoming HTTP request.
            call_next: Next middleware in the chain.

        Returns:
            The response with security headers applied.
        """
        response = await call_next(request)
        config = request.app.state.config
        production = config.get_str("app.env").strip().lower() == "production"
        api_url = (
            config.get_str("http.frontend.api_url").strip()
            or config.get_str("app.url").strip()
        )
        for name, value in security_headers(
            api_url=api_url,
            production=production,
        ).items():
            response.headers[name] = value
        return response


def origin_from_url(url: str) -> str:
    """Return the origin of an absolute URL, or an empty string.

    Args:
        url: Absolute URL whose scheme and host should be extracted.

    Returns:
        ``scheme://netloc`` when both are present, otherwise an empty string.
    """
    try:
        parts = urlsplit(url)
    except ValueError:
        return ""
    if not parts.scheme or not parts.netloc:
        return ""
    return f"{parts.scheme}://{parts.netloc}"
