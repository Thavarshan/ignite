"""Run repository checks from one command.

Usage: ``python -m ignite.tooling <command> [options]``.
"""

from __future__ import annotations

import sys
from importlib import import_module
from typing import TYPE_CHECKING, cast

from ignite.tooling import comments, licenses, python_standards, workflows

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

_MODULE_COMMANDS = {
    "python-standards": python_standards,
    "licenses": licenses,
    "comments": comments,
}
_COMMANDS = (
    "python-standards",
    "licenses",
    "workflows",
    "comments",
    "postman-collection",
)


def _generate_postman_collection(arguments: list[str]) -> int:
    """Generate the checked-in Postman collection."""
    if arguments:
        sys.stderr.write("postman-collection accepts no arguments.\n")
        return 1
    generator = cast(
        "Callable[[], int]",
        import_module("ignite.tooling.postman_collection").main,
    )
    return generator()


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
            "{python-standards,licenses,workflows,comments,"
            "postman-collection}\n",
        )
        return 0
    command, rest = arguments[0], arguments[1:]
    if command not in _COMMANDS:
        sys.stderr.write(f"Unknown tooling command: {command}\n")
        return 1
    if command == "postman-collection":
        return _generate_postman_collection(rest)
    if command in _MODULE_COMMANDS:
        module_main = cast(
            "Callable[[list[str]], int]",
            _MODULE_COMMANDS[command].main,
        )
        return module_main(rest)
    if rest:
        sys.stderr.write("workflows accepts no arguments.\n")
        return 1
    return workflows.main()


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
