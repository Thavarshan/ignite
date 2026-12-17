"""Base repository abstraction.

This module implements the base repository abstraction.
"""

from collections.abc import AsyncGenerator, Sequence
from contextlib import asynccontextmanager
from uuid import UUID

from sqlalchemy import inspect, select
from sqlalchemy.ext.asyncio import (
    AsyncSession,
)

from ignite.app.pagination.page import Page
from ignite.app.repositories.pagination import paginate


class Repository[ModelT]:
    """Generic data-access helpers built on SQLAlchemy.

    Write methods (:meth:`add`, :meth:`save`, :meth:`delete`) each run in
    a transaction via :meth:`transaction`; reads participate in the
    caller's transaction (the request-scoped session).
    """

    model: type[ModelT]

    def __init__(self, session: AsyncSession) -> None:
        """Store the request-scoped database session.

        Args:
            session: Database session.
        """
        self.session: AsyncSession = session

    @asynccontextmanager
    async def transaction(self) -> AsyncGenerator[None, None]:
        """Run the block in a database transaction.

        Commits on success and rolls back on error. Nested calls use a
        SAVEPOINT, mirroring Laravel's ``DB::transaction`` nesting:

        ```python
        async with repository.transaction():
            await repository.add(user)
        ```
        """
        if self.session.in_transaction():
            async with self.session.begin_nested():
                yield
        else:
            async with self.session.begin():
                yield

    async def find(
        self,
        identifier: int | UUID,
        *,
        for_update: bool = False,
    ) -> ModelT | None:
        """Return the record with ``identifier`` or ``None``.

        Args:
            identifier: Identifier to look up.
            for_update: Lock the row until the transaction ends, so a check
                made on the record still holds when it is written.

        Returns:
            The record with ``identifier`` or ``None``.
        """
        if not for_update:
            return await self.session.get(self.model, identifier)
        key = inspect(self.model).primary_key[0]
        statement = (
            select(self.model)
            .where(key == identifier)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return (await self.session.scalars(statement)).first()

    async def all(self, page: Page | None = None) -> Sequence[ModelT]:
        """Return the records for the model, optionally one page of them.

        Args:
            page: Window to return, or ``None`` for every record.

        Returns:
            The records for the model, ordered by identifier.
        """
        statement = paginate(
            select(self.model).order_by(*inspect(self.model).primary_key),
            page,
        )
        result = await self.session.scalars(statement)
        return result.all()

    async def first(self) -> ModelT | None:
        """Return the first record for the model, if any.

        Returns:
            The first record for the model, if any.
        """
        result = await self.session.scalars(select(self.model).limit(1))
        return result.first()

    async def add(self, instance: ModelT) -> ModelT:
        """Stage ``instance`` for insertion and flush its generated values.

        Args:
            instance: Model instance to persist.

        Returns:
            ``instance`` for insertion and flush its generated values.
        """
        async with self.transaction():
            return await self.save(instance)

    async def save(self, instance: ModelT) -> ModelT:
        """Stage ``instance`` for persistence and flush its changes.

        Args:
            instance: Model instance to persist.

        Returns:
            ``instance`` for persistence and flush its changes.
        """
        async with self.transaction():
            self.session.add(instance)
            await self.session.flush()
        await self.session.refresh(instance)
        return instance

    async def delete(self, instance: ModelT) -> None:
        """Stage ``instance`` for deletion and flush the change.

        Args:
            instance: Model instance to persist.
        """
        async with self.transaction():
            await self.session.delete(instance)
            await self.session.flush()
