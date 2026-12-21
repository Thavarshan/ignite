"""Tests for browser security response headers."""

from __future__ import annotations

from typing import Any

import httpx
import pytest
from fastapi import FastAPI

from ignite.app.http.middleware.security import (
    PERMISSIONS_POLICY,
    REFERRER_POLICY,
    SecurityHeadersMiddleware,
    content_security_policy,
    origin_from_url,
    security_headers,
)
from ignite.app.support.repository import Config


def make_app(config: dict[str, Any]) -> FastAPI:
    """Build an app wrapped in the security headers middleware."""
    app = FastAPI()
    app.state.config = Config(config)

    @app.get("/ping")
    async def ping() -> dict[str, str]:
        return {"status": "ok"}

    app.add_middleware(SecurityHeadersMiddleware)
    return app


async def request(
    app: FastAPI,
    path: str = "/ping",
    **kwargs: Any,
) -> httpx.Response:
    """Send a GET request to ``app``."""
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        return await client.get(path, **kwargs)


def test_content_security_policy_allows_only_api_origin() -> None:
    """Restrict script/connect sources while allowing the API origin."""
    policy = content_security_policy(
        api_url="https://api.example.com/v1/",
        production=True,
    )

    assert policy.startswith("default-src 'self'")
    assert "connect-src 'self' https://api.example.com;" in policy
    assert "script-src 'self' 'unsafe-inline';" in policy
    assert "style-src 'self' 'unsafe-inline'" in policy
    assert "img-src 'self' data: blob:" in policy
    assert "font-src 'self' data:" in policy
    assert "object-src 'none'" in policy
    assert "base-uri 'self'" in policy
    assert "form-action 'self'" in policy
    assert "frame-ancestors 'none'" in policy
    assert "upgrade-insecure-requests" in policy
    assert "unsafe-eval" not in policy
    assert "ws:" not in policy


def test_content_security_policy_relaxes_development_only() -> None:
    """Allow eval and websockets in development without HTTPS upgrades."""
    policy = content_security_policy(
        api_url="http://localhost:8000",
        production=False,
    )

    assert "'unsafe-eval'" in policy
    assert "connect-src 'self' http://localhost:8000 ws: wss:" in policy
    assert "upgrade-insecure-requests" not in policy


def test_content_security_policy_ignores_invalid_urls() -> None:
    """Fall back to same-origin when the API URL has no usable origin."""
    assert origin_from_url("not a url") == ""
    assert origin_from_url("http://[::1") == ""
    policy = content_security_policy(api_url="not a url", production=True)

    assert "connect-src 'self';" in policy


def test_security_headers_include_hsts_only_in_production() -> None:
    """Add HSTS for production responses and omit it otherwise."""
    production = security_headers("https://api.example.com", production=True)
    development = security_headers(
        "https://api.example.com",
        production=False,
    )

    assert production["X-Content-Type-Options"] == "nosniff"
    assert production["X-Frame-Options"] == "DENY"
    assert production["Referrer-Policy"] == REFERRER_POLICY
    assert production["Permissions-Policy"] == PERMISSIONS_POLICY
    assert production["Strict-Transport-Security"] == (
        "max-age=63072000; includeSubDomains"
    )
    assert "Strict-Transport-Security" not in development
    assert "Content-Security-Policy" in development


@pytest.mark.parametrize(
    ("app_env", "api_url", "app_url", "expected_origin", "production"),
    [
        (
            "production",
            "https://api.example.com",
            "",
            "https://api.example.com",
            True,
        ),
        (
            "production",
            "",
            "https://fallback.example.com",
            "https://fallback.example.com",
            True,
        ),
        ("local", "http://localhost:8000", "", "http://localhost:8000", False),
    ],
)
async def test_security_headers_middleware(
    app_env: str,
    api_url: str,
    app_url: str,
    expected_origin: str,
    production: bool,
) -> None:
    """Attach configured security headers to every response."""
    app = make_app(
        {
            "app": {"env": app_env, "url": app_url},
            "http": {"frontend": {"api_url": api_url}},
        },
    )

    response = await request(app)

    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == REFERRER_POLICY
    assert response.headers["permissions-policy"] == PERMISSIONS_POLICY
    assert expected_origin in response.headers["content-security-policy"]
    if production:
        assert "strict-transport-security" in response.headers
        assert (
            "upgrade-insecure-requests"
            in response.headers["content-security-policy"]
        )
    else:
        assert "strict-transport-security" not in response.headers
