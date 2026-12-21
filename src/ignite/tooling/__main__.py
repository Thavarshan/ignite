"""Run repository checks from one command.

Usage: ``python -m ignite.tooling <command> [options]``.
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from ignite.tooling import comments, licenses, python_standards, workflows

if TYPE_CHECKING:
    from collections.abc import Sequence

_COMMANDS = ("python-standards", "licenses", "workflows", "comments")


def main(argv: Sequence[str] | None = None) -> int:
    """Dispatch a repository tooling subcommand.

    Args:
        argv: Optional command-line arguments instead of ``sys.argv``.

    Returns:
        Zero when the selected check passes, otherwise one.
    """
    arguments = list(sys.argv[1:] if argv is None else argv)
    if not arguments:
        sys.stdout.write(
            "usage: python -m ignite.tooling "
            "{python-standards,licenses,workflows,comments}\n",
        )
        return 0
    command, rest = arguments[0], arguments[1:]
    if command not in _COMMANDS:
        sys.stderr.write(f"Unknown tooling command: {command}\n")
        return 1
    if command == "python-standards":
        return python_standards.main(rest)
    if command == "licenses":
        return licenses.main(rest)
    if command == "comments":
        return comments.main(rest)
    if rest:
        sys.stderr.write("workflows accepts no arguments.\n")
        return 1
    return workflows.main()


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
