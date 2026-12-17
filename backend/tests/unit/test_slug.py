"""Tests for slug generation helpers."""

from __future__ import annotations

from ignite.app.support.slug import slugify, unique_slug


def test_slugify_normalizes_text() -> None:
    """Normalise accents, punctuation and whitespace into a slug."""
    assert slugify("Café & Tea!") == "cafe-tea"


def test_slugify_uses_fallback() -> None:
    """Use the fallback when the value has no alphanumeric characters."""
    assert slugify("!!!", fallback="channel") == "channel"


async def test_unique_slug_appends_suffix_until_free() -> None:
    """Append numeric suffixes while candidates are already taken."""
    taken = {"hello", "hello-2"}

    async def exists(candidate: str) -> bool:
        return candidate in taken

    assert await unique_slug("Hello!", exists) == "hello-3"


async def test_unique_slug_keeps_current_slug() -> None:
    """Keep the current slug when it is the next free candidate."""
    taken = {"hello", "hello-2"}

    async def exists(candidate: str) -> bool:
        return candidate in taken

    assert await unique_slug("Hello", exists, current="hello-2") == "hello-2"
