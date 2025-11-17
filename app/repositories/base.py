from __future__ import annotations

from typing import Any, Generic, Sequence, TypeVar

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import Selectable

T = TypeVar("T")


class BaseRepository(Generic[T]):
    def __init__(self, session: AsyncSession, model: type[T]) -> None:
        self.session = session
        self.model = model

    async def list(self, stmt: Select | None = None) -> Sequence[T]:
        statement = stmt or select(self.model)
        result = await self.session.execute(statement)
        return result.scalars().all()

    async def get(self, entity_id: Any) -> T | None:
        return await self.session.get(self.model, entity_id)

    async def add(self, instance: T) -> T:
        self.session.add(instance)
        return instance

    async def delete(self, instance: T) -> None:
        await self.session.delete(instance)

    async def flush(self) -> None:
        await self.session.flush()

