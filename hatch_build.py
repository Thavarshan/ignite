"""Hatch build hook for the root-built Vite single-page application.

The Vite build writes to ``public`` at the repository root. Wheels package
that directory under ``ignite/resources/public`` so an installed release
can serve the SPA without relying on the source checkout layout.
"""

from __future__ import annotations

from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface

PUBLIC_DIR = Path(__file__).resolve().parent / "public"
WHEEL_PUBLIC_PATH = "ignite/resources/public"


class CustomBuildHook(BuildHookInterface):
    """Map the root public build directory into the wheel package."""

    def initialize(
        self,
        version: str,
        build_data: dict[str, object],
    ) -> None:
        """Add the SPA build to wheel targets when it exists.

        Args:
            version: Build target version identifier.
            build_data: Mutable Hatch build configuration.
        """
        del version
        if self.target_name == "sdist" or not PUBLIC_DIR.is_dir():
            return
        force_include = build_data.setdefault("force_include", {})
        if isinstance(force_include, dict):
            force_include[str(PUBLIC_DIR)] = WHEEL_PUBLIC_PATH
