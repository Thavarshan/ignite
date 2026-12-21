"""Audit runtime dependency licenses against the project policy.

The policy fails closed on strong copyleft licenses (GPL/AGPL)
anywhere in the runtime dependency closure. Weak copyleft and
permissive licenses (MIT, Apache, BSD, PSF, LGPL, MPL) pass.
Development-only tools are excluded by construction: only
packages reachable from the runtime dependencies declared in
``pyproject.toml`` and production npm packages are inspected.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess  # nosec B404
import sys
import tomllib
from importlib.metadata import Distribution, distributions
from pathlib import Path
from typing import TYPE_CHECKING, cast

from packaging.requirements import Requirement

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = [
    "classify_license",
    "main",
    "node_license_violations",
    "runtime_closure",
]

_NORMALIZE = re.compile(r"[-_.]+")

NODE_ALLOWED = frozenset(
    {
        "0BSD",
        "Apache-2.0",
        "BlueOak-1.0.0",
        "BSD-2-Clause",
        "BSD-3-Clause",
        "CC-BY-4.0",
        "CC0-1.0",
        "ISC",
        "LGPL-2.1-or-later",
        "LGPL-3.0-or-later",
        "MIT",
        "MPL-2.0",
        "PSF-2.0",
    },
)


def _normalize(name: str) -> str:
    """Normalize a distribution name for comparison.

    Args:
        name: Distribution name as declared or reported.

    Returns:
        Lowercase name with runs of ``-_.`` collapsed to ``-``.
    """
    return _NORMALIZE.sub("-", name).lower()


def classify_license(license_text: str) -> bool:
    """Report whether a license string satisfies the project policy.

    Args:
        license_text: License name or expression reported for a
            distribution, for example by ``pip-licenses``.

    Returns:
        True when the license is permissive or weakly copyleft,
        False for strong copyleft or an unknown license.
    """
    text = license_text.upper()
    if not text.strip():
        return False
    # Remove weak-copyleft LGPL spellings so the GPL check below
    # only sees strong copyleft (GPL/AGPL) expressions.
    remainder = text.replace("LGPL", "")
    remainder = remainder.replace("LESSER GENERAL PUBLIC LICENSE", "")
    if "AGPL" in remainder:
        return False
    return "GPL" not in remainder and (
        "GENERAL PUBLIC LICENSE" not in remainder
    )


def runtime_closure(
    direct: set[str],
    requires: dict[str, list[str]],
) -> set[str]:
    """Compute every distribution reachable from runtime roots.

    Args:
        direct: Normalized names of the declared runtime
            dependencies.
        requires: Mapping of normalized distribution names to
            the normalized names they require at runtime.

    Returns:
        The full set of reachable distribution names, including
        the direct dependencies themselves.
    """
    closure: set[str] = set()
    pending = list(direct)
    while pending:
        name = pending.pop()
        if name in closure:
            continue
        closure.add(name)
        pending.extend(requires.get(name, []))
    return closure


def _direct_runtime_names(root: Path) -> set[str]:
    """Read runtime dependency names from ``pyproject.toml``.

    Args:
        root: Repository root containing ``pyproject.toml``.

    Returns:
        Normalized names of the declared runtime dependencies.
    """
    data = tomllib.loads(
        (root / "pyproject.toml").read_text(encoding="utf-8"),
    )
    requirements = data["project"]["dependencies"]
    return {_normalize(Requirement(entry).name) for entry in requirements}


def _license_text(dist: Distribution) -> str:
    """Return the declared license of ``dist``, as ``pip-licenses`` reports it.

    Args:
        dist: Installed distribution.

    Returns:
        The license expression, the license field, the license classifiers,
        or ``UNKNOWN`` when none are declared.
    """
    expression = dist.metadata.get("License-Expression")
    if expression:
        return expression
    field = dist.metadata.get("License")
    if field and field != "UNKNOWN":
        return field
    classifiers = [
        item.split("::")[-1].strip()
        for item in dist.metadata.get_all("Classifier") or []
        if item.startswith("License ::")
    ]
    return ", ".join(classifiers) or "UNKNOWN"


def _installed() -> tuple[dict[str, str], dict[str, list[str]]]:
    """Read installed distributions and their runtime requirements.

    Returns:
        A pair of mappings: normalized name to license text, and
        normalized name to required distribution names.
    """
    licenses: dict[str, str] = {}
    requires: dict[str, list[str]] = {}
    for dist in distributions():
        name = _normalize(dist.metadata["Name"])
        licenses[name] = _license_text(dist)
        entries: list[str] = []
        for requirement in dist.requires or []:
            parsed = Requirement(requirement)
            if parsed.marker is not None and not parsed.marker.evaluate():
                # Optional extras and other environments are not
                # runtime needs of the current platform.
                continue
            entries.append(_normalize(parsed.name))
        requires[name] = entries
    return licenses, requires


def _declared_node_license(manifest: object) -> str:
    """Return the license expression declared by an npm package manifest.

    Args:
        manifest: Parsed ``package.json`` content.

    Returns:
        The declared license expression, or an empty string.
    """
    if not isinstance(manifest, dict):
        return ""
    mapping = cast("dict[str, object]", manifest)
    license_value = mapping.get("license")
    if isinstance(license_value, str):
        return license_value
    if isinstance(license_value, dict):
        license_type = cast("dict[str, object]", license_value).get("type")
        if isinstance(license_type, str):
            return license_type
    licenses = mapping.get("licenses")
    if not isinstance(licenses, list):
        return ""
    names: list[str] = []
    for item in cast("list[object]", licenses):
        if isinstance(item, str):
            names.append(item)
        elif isinstance(item, dict):
            item_type = cast("dict[str, object]", item).get("type")
            if isinstance(item_type, str):
                names.append(item_type)
    return " OR ".join(names)


def _is_node_license_allowed(expression: str) -> bool:
    """Report whether an npm license expression satisfies the policy.

    Args:
        expression: License expression from a package manifest.

    Returns:
        True when the expression is allowed.
    """
    cleaned = re.sub(r"[()]", "", expression).strip()
    if cleaned == "":
        return False
    return any(
        all(license_name.strip() in NODE_ALLOWED for license_name in part)
        for part in (
            option.split(" AND ") for option in re.split(r"\s+OR\s+", cleaned)
        )
    )


def node_license_violations(root: Path) -> tuple[int, list[str]]:
    """Audit production npm packages and return the count and violations.

    Args:
        root: Repository root containing ``package.json``.

    Returns:
        The number of checked packages and human-readable violations.
    """
    npm = shutil.which("npm")
    if npm is None:
        message = "npm executable not found on PATH"
        raise RuntimeError(message)
    completed = subprocess.run(  # noqa: S603  # nosec B603
        [npm, "ls", "--omit=dev", "--all", "--parseable"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    dirs = [
        Path(line.strip())
        for line in completed.stdout.splitlines()
        if line.strip() and Path(line.strip()).resolve() != root.resolve()
    ]
    violations: list[str] = []
    for directory in dirs:
        manifest = json.loads(
            (directory / "package.json").read_text(encoding="utf-8"),
        )
        expression = _declared_node_license(manifest)
        if not _is_node_license_allowed(expression):
            label = expression or "no license declared"
            violations.append(f"{directory}: {label}")
    return len(dirs), violations


def main(argv: Sequence[str] | None = None) -> int:
    """Audit runtime licenses and return a process status.

    Args:
        argv: Optional command-line arguments instead of ``sys.argv``.

    Returns:
        Zero when every runtime license satisfies the policy,
        otherwise one.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[3],
        help="repository root containing pyproject.toml and package.json",
    )
    args = parser.parse_args(argv)
    licenses, requires = _installed()
    closure = runtime_closure(_direct_runtime_names(args.root), requires)
    violations = [
        f"python:{name}: {licenses.get(name, '<missing>')}"
        for name in sorted(closure)
        if not classify_license(licenses.get(name, ""))
    ]
    node_count, node_violations = node_license_violations(args.root)
    violations.extend(f"npm:{entry}" for entry in node_violations)
    if violations:
        for violation in violations:
            sys.stderr.write(f"ERROR: disallowed license: {violation}\n")
        return 1
    sys.stdout.write(
        f"Runtime license policy passed ({len(closure)} Python packages, "
        f"{node_count} npm production packages).\n",
    )
    return 0
