from __future__ import annotations

import uuid
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.entities import AnalysisJob, AnalysisResult
from app.repositories.base import BaseRepository


class AnalysisJobRepository(BaseRepository[AnalysisJob]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, AnalysisJob)

    async def get_with_results(self, job_id: uuid.UUID) -> AnalysisJob | None:
        stmt = select(AnalysisJob).where(AnalysisJob.id == job_id).options(selectinload(AnalysisJob.results))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_dataset(self, dataset_id: uuid.UUID) -> Sequence[AnalysisJob]:
        stmt = select(AnalysisJob).where(AnalysisJob.dataset_id == dataset_id).order_by(AnalysisJob.created_at.desc())
        data = await self.session.execute(stmt)
        return data.scalars().all()


class AnalysisResultRepository(BaseRepository[AnalysisResult]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, AnalysisResult)

