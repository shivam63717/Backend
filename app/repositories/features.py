from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.entities import FeatureOperation
from app.repositories.base import BaseRepository


class FeatureOperationRepository(BaseRepository[FeatureOperation]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, FeatureOperation)

    async def get_with_results(self, operation_id: uuid.UUID) -> FeatureOperation | None:
        stmt = select(FeatureOperation).where(FeatureOperation.id == operation_id).options(selectinload(FeatureOperation.results))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

