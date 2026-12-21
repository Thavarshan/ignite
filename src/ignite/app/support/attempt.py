"""Attempt an awaitable and return expected failures as data.

This module implements the attempt an awaitable and return expected failures as
data.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ignite.app.support.err import Err
from ignite.app.support.ok import Ok

if TYPE_CHECKING:
    from collections.abc import Awaitable


type Result[T, E: Exception] = Ok[T] | Err[E]


async def attempt[T, E: Exception](
    awaitable: Awaitable[T],
    *,
    catch: type[E] | tuple[type[E], ...],
) -> Result[T, E]:
    """Await a value and return expected failures as data.

    Exceptions that do not match ``catch`` propagate to the caller.
    Task cancellation also propagates, unless you explicitly widen
    the type constraints to include it.
    """
    try:
        return Ok(await awaitable)
    except catch as error:
        return Err(error)
