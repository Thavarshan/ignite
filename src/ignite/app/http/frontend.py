"""Built frontend discovery and single-page application responses.

This module resolves where the Vite build lives, decides whether FastAPI
serves it, and produces the fallback response for browser page routes.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING
from urllib.parse import unquote

from starlette.responses import FileResponse

from ignite.app.support.path import matches_path

if TYPE_CHECKING:
    from starlette.requests import Request

    from ignite.app.support.repository import Config

REPOSITORY_ROOT = Path(__file__).resolve().parents[4]
REPO_PUBLIC_DIR = REPOSITORY_ROOT / "public"
# Resolved relative to the installed ``ignite`` package when packaged.
PACKAGE_PUBLIC_DIR = (
    Path(__file__).resolve().parents[2] / "resources" / "public"
)
API_PREFIXES = (
    "/v1",
    "/health",
    "/up",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/metrics",
    "/storage",
)
ASSET_PREFIX = "/assets"
SPA_METHODS = frozenset({"GET", "HEAD"})


@dataclass(frozen=True)
class Frontend:
    """Resolved settings for serving the built web application.

    Attributes:
        enabled: Whether FastAPI serves the SPA.
        public_dir: Directory that holds the built files.
        index_file: The built ``index.html`` entry point.
    """

    enabled: bool
    public_dir: Path
    index_file: Path

    @property
    def assets_dir(self) -> Path:
        """Return the directory containing Vite's hashed assets.

        Returns:
            The ``assets`` directory inside the public directory.
        """
        return self.public_dir / "assets"


def is_api_path(path: str) -> bool:
    """Return whether ``path`` belongs to the HTTP API.

    Args:
        path: Request path to classify.

    Returns:
        Whether ``path`` is an API, documentation, health or metrics path.
    """
    return matches_path(path, API_PREFIXES)


def is_asset_path(path: str) -> bool:
    """Return whether ``path`` addresses built frontend assets.

    Args:
        path: Request path to classify.

    Returns:
        Whether ``path`` is under ``/assets``.
    """
    return matches_path(path, (ASSET_PREFIX,))


def resolve_frontend(config: Config) -> Frontend:
    """Resolve frontend serving settings from application configuration.

    Public directory discovery checks an explicit setting first, then the
    repository layout and the installed package layout.

    Args:
        config: Application configuration.

    Returns:
        The resolved frontend settings.
    """
    public_dir = _public_directory(config)
    index_file = public_dir / "index.html"
    return Frontend(
        enabled=_enabled(config, index_file),
        public_dir=public_dir,
        index_file=index_file,
    )


def spa_bypasses_json(
    frontend: Frontend,
    method: str,
    path: str,
) -> bool:
    """Return whether a page request should skip JSON-only enforcement.

    Args:
        frontend: Resolved frontend settings.
        method: HTTP method of the request.
        path: Request path.

    Returns:
        Whether the request is a browser page or asset request.
    """
    return (
        frontend.enabled
        and method.upper() in SPA_METHODS
        and not is_api_path(path)
    )


def spa_response(
    request: Request,
    frontend: Frontend,
) -> FileResponse | None:
    """Build the static or index response for an SPA route.

    Args:
        request: Incoming HTTP request.
        frontend: Resolved frontend settings.

    Returns:
        The file response when one can be served, otherwise ``None``.
    """
    path = request.url.path
    if (
        not frontend.enabled
        or request.method.upper() not in SPA_METHODS
        or is_api_path(path)
        or is_asset_path(path)
    ):
        return None
    target = _public_file(frontend.public_dir, path)
    if target is None and frontend.index_file.is_file():
        target = frontend.index_file
    if target is None:
        return None
    return FileResponse(target)


def _public_directory(config: Config) -> Path:
    """Resolve the configured or conventional public directory."""
    configured = config.get_str("http.frontend.public_dir").strip()
    if configured:
        path = Path(configured).expanduser()
        return path if path.is_absolute() else REPOSITORY_ROOT / path
    for candidate in (REPO_PUBLIC_DIR, PACKAGE_PUBLIC_DIR):
        if (candidate / "index.html").is_file():
            return candidate
    return REPO_PUBLIC_DIR


def _enabled(config: Config, index_file: Path) -> bool:
    """Return whether SPA serving is explicitly set or auto-enabled."""
    override = _override(config)
    if override is not None:
        return override
    production = config.get_str("app.env").strip().lower() == "production"
    return production and index_file.is_file()


def _override(config: Config) -> bool | None:
    """Read the tri-state frontend enabled override."""
    value = config.get("http.frontend.enabled")
    if isinstance(value, bool):
        return value
    if value is None:
        return None
    text = str(value).strip().lower()
    if text == "":
        return None
    if text in frozenset({"on", "yes", "true", "1"}):
        return True
    if text in frozenset({"no", "off", "false", "0"}):
        return False
    return None


def _public_file(public_dir: Path, path: str) -> Path | None:
    """Return an existing file below ``public_dir`` for ``path``."""
    decoded = unquote(path)
    if "\x00" in decoded:
        return None
    relative = PurePosixPath(decoded.lstrip("/"))
    if not relative.parts or ".." in relative.parts:
        return None
    root = public_dir.resolve()
    candidate = (root / Path(*relative.parts)).resolve()
    if not candidate.is_relative_to(root) or not candidate.is_file():
        return None
    return candidate
