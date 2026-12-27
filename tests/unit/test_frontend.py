"""Tests for built frontend discovery and SPA responses."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.requests import Request
from starlette.responses import FileResponse

from ignite.app.foundation import Application
from ignite.app.foundation.config_validator import ConfigValidator
from ignite.app.http.frontend import (
    API_PREFIXES,
    ASSET_PREFIX,
    Frontend,
    is_api_path,
    is_asset_path,
    resolve_frontend,
    spa_bypasses_json,
    spa_response,
)
from ignite.app.http.middleware.security import SecurityHeadersMiddleware
from ignite.bootstrap import create_container
from tests.unit.fakes.builders import build_yaml_config

if TYPE_CHECKING:
    from starlette.types import Scope

    from ignite.app.support.repository import Config


def config_with_frontend(
    public_dir: Path | str | None = None,
    *,
    enabled: object = None,
    env: str = "production",
    api_url: str = "",
) -> Config:
    """Build configuration with the given frontend settings."""
    base = build_yaml_config()
    app = dict(base.section("app"))
    app["env"] = env
    app["name"] = "Ignite"
    app["debug"] = False
    app["key"] = "test-key"
    app["url"] = "http://localhost:8000"
    app["web_url"] = "http://localhost:3000"
    frontend: dict[str, object] = {"api_url": api_url}
    if public_dir is not None:
        frontend["public_dir"] = str(public_dir)
    else:
        frontend["public_dir"] = ""
    if enabled is not None:
        frontend["enabled"] = enabled
    else:
        frontend["enabled"] = ""
    http = dict(base.section("http"))
    http["frontend"] = frontend
    return build_yaml_config(app=app, http=http)


def make_public(tmp_path: Path, *, index: bool = True) -> Path:
    """Create a public directory holding a sample Vite build."""
    public = tmp_path / "public"
    (public / "assets").mkdir(parents=True)
    (public / "assets" / "app.js").write_text("console.log('app');")
    (public / "favicon.svg").write_text("<svg />")
    if index:
        (public / "index.html").write_text('<div id="root"></div>')
    return public


def scope_for(path: str, method: str = "GET") -> Scope:
    """Build an HTTP scope for a request without running an app."""
    return {
        "type": "http",
        "method": method,
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "headers": [],
        "scheme": "http",
        "server": ("test", 80),
        "client": ("127.0.0.1", 1234),
        "root_path": "",
        "app": FastAPI(),
    }


def request_for(path: str, method: str = "GET") -> Request:
    """Build a Starlette request for a path and method."""
    return Request(scope_for(path, method))


def test_api_and_asset_path_classification() -> None:
    """Classify API, asset and page paths."""
    for prefix in API_PREFIXES:
        assert is_api_path(prefix)
        assert is_api_path(f"{prefix}/nested")
    assert not is_api_path("/login")
    assert not is_api_path("/v2/users")
    assert ASSET_PREFIX == "/assets"
    assert is_asset_path("/assets")
    assert is_asset_path("/assets/app.js")
    assert not is_asset_path("/login")


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (True, True),
        (False, False),
        ("true", True),
        ("TRUE", True),
        ("on", True),
        ("yes", True),
        ("1", True),
        ("false", False),
        ("off", False),
        ("no", False),
        ("0", False),
        ("", False),
        ("unexpected", False),
    ],
)
def test_enabled_override_parses_boolean_spellings(
    value: object,
    expected: bool,
) -> None:
    """Parse explicit frontend enabled overrides."""
    frontend = resolve_frontend(
        config_with_frontend(None, enabled=value, env="local"),
    )

    assert frontend.enabled is expected


def test_resolve_frontend_auto_enables_production_build(
    tmp_path: Path,
) -> None:
    """Auto-enable serving in production when index.html exists."""
    public = make_public(tmp_path)

    frontend = resolve_frontend(config_with_frontend(public))

    assert frontend.enabled is True
    assert frontend.public_dir == public
    assert frontend.index_file == public / "index.html"
    assert frontend.assets_dir == public / "assets"


def test_resolve_frontend_does_not_auto_enable_local_or_missing_build(
    tmp_path: Path,
) -> None:
    """Keep automatic serving off outside production or without a build."""
    public = make_public(tmp_path)

    assert (
        resolve_frontend(config_with_frontend(public, env="local")).enabled
        is False
    )
    assert (
        resolve_frontend(config_with_frontend(tmp_path / "none")).enabled
        is False
    )


def test_resolve_frontend_resolves_relative_public_dir() -> None:
    """Resolve relative public paths against the repository root."""
    frontend = resolve_frontend(config_with_frontend("missing/frontend"))

    assert frontend.public_dir.is_absolute()
    assert frontend.public_dir.name == "frontend"


def test_resolve_frontend_falls_back_to_repository_conventions(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Discover conventional public directories when not configured."""
    repo = tmp_path / "repo"
    container = tmp_path / "container"
    repo.mkdir()
    container.mkdir()
    monkeypatch.setattr("ignite.app.http.frontend.REPO_PUBLIC_DIR", repo)
    monkeypatch.setattr(
        "ignite.app.http.frontend.PACKAGE_PUBLIC_DIR", container
    )
    config = config_with_frontend(None)

    assert resolve_frontend(config).public_dir == repo
    (container / "index.html").write_text("<html></html>")
    assert resolve_frontend(config).public_dir == container
    assert resolve_frontend(config).index_file == container / "index.html"


def test_spa_bypasses_json_only_for_enabled_browser_page_requests(
    tmp_path: Path,
) -> None:
    """Bypass JSON checks for SPA pages but not API endpoints or mutations."""
    frontend = resolve_frontend(config_with_frontend(make_public(tmp_path)))

    assert spa_bypasses_json(frontend, "GET", "/login")
    assert spa_bypasses_json(frontend, "head", "/missing")
    assert not spa_bypasses_json(frontend, "POST", "/login")
    assert not spa_bypasses_json(frontend, "GET", "/v1/users")
    disabled = Frontend(
        enabled=False, public_dir=tmp_path, index_file=tmp_path / "index.html"
    )
    assert not spa_bypasses_json(disabled, "GET", "/login")


def test_spa_response_serves_files_and_falls_back_to_index(
    tmp_path: Path,
) -> None:
    """Serve files, fall back to index.html and reject invalid requests."""
    public = make_public(tmp_path)
    frontend = Frontend(
        enabled=True,
        public_dir=public,
        index_file=public / "index.html",
    )

    file_response = spa_response(request_for("/favicon.svg"), frontend)
    assert isinstance(file_response, FileResponse)
    assert Path(file_response.path) == public / "favicon.svg"

    index_response = spa_response(request_for("/dashboard"), frontend)
    assert isinstance(index_response, FileResponse)
    assert Path(index_response.path) == public / "index.html"

    assert spa_response(request_for("/dashboard", "POST"), frontend) is None
    assert spa_response(request_for("/v1/users"), frontend) is None
    assert spa_response(request_for("/assets/app.js"), frontend) is None
    disabled = Frontend(
        enabled=False,
        public_dir=public,
        index_file=public / "index.html",
    )
    assert spa_response(request_for("/favicon.svg"), disabled) is None


def test_spa_response_returns_none_without_index_or_valid_file(
    tmp_path: Path,
) -> None:
    """Return no response when neither a file nor index exists."""
    public = make_public(tmp_path, index=False)
    frontend = Frontend(
        enabled=True,
        public_dir=public,
        index_file=public / "index.html",
    )

    assert spa_response(request_for("/dashboard"), frontend) is None


@pytest.mark.parametrize(
    "path",
    [
        "/%2e%2e/%2e%2e/etc/passwd",
        "/../secret",
        "/assets/../../secret",
        "/bad%00name",
        "/",
        "/assets",
    ],
)
def test_spa_response_rejects_unsafe_or_directory_paths(
    tmp_path: Path,
    path: str,
) -> None:
    """Reject traversal, NUL, root and directory paths."""
    public = make_public(tmp_path)
    (tmp_path / "secret").write_text("secret")
    frontend = Frontend(
        enabled=True,
        public_dir=public,
        index_file=public / "index.html",
    )

    response = spa_response(request_for(path), frontend)

    if isinstance(response, FileResponse):
        assert Path(response.path) == public / "index.html"
    else:
        assert response is None


def test_spa_response_serves_encoded_file_name(tmp_path: Path) -> None:
    """Decode URL-encoded static file paths safely."""
    public = make_public(tmp_path)
    (public / "a b.txt").write_text("text")
    frontend = Frontend(
        enabled=True,
        public_dir=public,
        index_file=public / "index.html",
    )

    response = spa_response(request_for("/a%20b.txt"), frontend)

    assert isinstance(response, FileResponse)
    assert Path(response.path) == public / "a b.txt"


def test_application_serves_spa_assets_and_falls_back_for_pages(
    tmp_path: Path,
) -> None:
    """Serve built assets and pages after API and documentation routes."""
    public = make_public(tmp_path)
    config = config_with_frontend(public)
    ConfigValidator().validate(config)
    app = (
        Application.configure(create_container, config)
        .with_middleware((SecurityHeadersMiddleware,))
        .create()
    )
    with TestClient(app) as client:
        page = client.get("/dashboard")
        assert page.status_code == 200
        assert 'id="root"' in page.text

        asset = client.get("/assets/app.js")
        assert asset.status_code == 200
        assert "console.log" in asset.text

        file = client.get("/favicon.svg")
        assert file.status_code == 200

        api = client.get("/openapi.json")
        assert api.status_code == 200
        assert api.json()["openapi"]

        docs = client.get("/docs")
        assert docs.status_code == 200
        assert "Swagger UI" in docs.text

        missing_asset = client.get("/assets/missing.js")
        assert missing_asset.status_code == 404
