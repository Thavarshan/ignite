"""Set-difference helper for syncing pivot assignments.

This module implements the calculation of which assignments to attach and
which to detach when a collection is replaced.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence


def changed_ids(
    current: set[int],
    desired: Sequence[int],
) -> tuple[list[int], list[int]]:
    """Return the identifiers to attach and to detach to reach ``desired``.

    Duplicate identifiers in ``desired`` are attached once, in order. The
    identifiers to detach are returned in ascending order.

    Args:
        current: Identifiers currently assigned.
        desired: Identifiers that should be assigned afterwards.

    Returns:
        The identifiers to attach, and the identifiers to detach.
    """
    attach = [item for item in dict.fromkeys(desired) if item not in current]
    detach = sorted(current.difference(desired))
    return attach, detach
