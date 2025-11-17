from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import AnalyticsJob
from app.repositories.base import BaseRepository


class AnalyticsJobRepository(BaseRepository[AnalyticsJob]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, AnalyticsJob)

