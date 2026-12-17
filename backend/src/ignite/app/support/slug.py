"""Slug generation helpers.

This module implements slug generation helpers.
"""

from __future__ import annotations

import re
import unicodedata
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

_NON_ALPHANUMERIC = re.compile(r"[^a-z0-9]+")


def slugify(value: str, *, fallback: str = "item") -> str:
    """Convert ``value`` into a lowercase hyphenated slug.

    Args:
        value: Human-readable text to convert.
        fallback: Slug returned when ``value`` has no alphanumeric
            characters.

    Returns:
        A lowercase slug containing letters, digits and hyphens.
    """
    normalized = unicodedata.normalize("NFKD", value)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    slug = _NON_ALPHANUMERIC.sub("-", ascii_text.lower()).strip("-")
    return slug or fallback


async def unique_slug(
    value: str,
    exists: Callable[[str], Awaitable[bool]],
    *,
    fallback: str = "item",
    current: str | None = None,
) -> str:
    """Return a slug derived from ``value`` that is not taken.

    Args:
        value: Human-readable text to convert.
        exists: Async predicate reporting whether a slug is taken.
        fallback: Slug used when ``value`` has no alphanumeric
            characters.
        current: Existing slug of the record being updated.

    Returns:
        A slug that no other record currently uses.
    """
    base = slugify(value, fallback=fallback)
    candidate = base
    suffix = 2
    while candidate != current and await exists(candidate):
        candidate = f"{base}-{suffix}"
        suffix += 1
    return candidate
