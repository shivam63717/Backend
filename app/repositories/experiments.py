from __future__ import annotations

import uuid
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.entities import Experiment, ExperimentRun
from app.repositories.base import BaseRepository


class ExperimentRepository(BaseRepository[Experiment]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Experiment)

    async def list_with_runs(self) -> Sequence[Experiment]:
        stmt = select(Experiment).options(selectinload(Experiment.runs))
        data = await self.session.execute(stmt)
        return data.scalars().all()

    async def get_with_runs(self, experiment_id: uuid.UUID) -> Experiment | None:
        stmt = select(Experiment).where(Experiment.id == experiment_id).options(selectinload(Experiment.runs))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()


class ExperimentRunRepository(BaseRepository[ExperimentRun]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, ExperimentRun)

