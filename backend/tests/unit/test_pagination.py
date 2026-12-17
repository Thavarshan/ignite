"""Tests for pagination windows and the list query layer."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from ignite.app.http.requests.paginate import PaginateRequest
from ignite.app.pagination.page import MAX_PAGE_LIMIT, Page
from tests.unit.fakes import (
    RecordingDispatcher,
    build_channel_service,
    build_user_service,
)

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


def test_page_defaults_to_the_maximum_limit() -> None:
    """Return up to the maximum limit when no window is given."""
    page = Page()

    assert page.limit == MAX_PAGE_LIMIT
    assert page.offset == 0


@pytest.mark.parametrize(
    ("limit", "offset"),
    [(0, 0), (MAX_PAGE_LIMIT + 1, 0), (1, -1)],
)
def test_page_rejects_windows_out_of_range(limit: int, offset: int) -> None:
    """Refuse limits and offsets outside the supported range."""
    with pytest.raises(ValueError, match=r"limit|offset"):
        Page(limit=limit, offset=offset)


def test_paginate_request_selects_a_page() -> None:
    """Convert query parameters into a page window."""
    request = PaginateRequest(limit=5, offset=10)

    assert request.page() == Page(limit=5, offset=10)
    assert PaginateRequest().page() == Page()


async def test_repository_returns_one_window_of_records(
    session: AsyncSession,
) -> None:
    """Return the requested slice of a collection in identifier order."""
    dispatcher = RecordingDispatcher()
    owner = await build_user_service(session, dispatcher).create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )
    channels = build_channel_service(session, dispatcher)
    created = [
        await channels.create(name=f"Channel {index}", user_id=owner.id)
        for index in range(3)
    ]

    everything = await channels.list()
    first_two = await channels.list(Page(limit=2))
    last = await channels.list(Page(limit=2, offset=2))

    assert [channel.id for channel in everything] == [
        channel.id for channel in created
    ]
    assert [channel.id for channel in first_two] == [
        created[0].id,
        created[1].id,
    ]
    assert [channel.id for channel in last] == [created[2].id]
