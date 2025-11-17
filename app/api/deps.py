from __future__ import annotations

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache.redis import RedisCache, get_redis
from app.db.session import get_session
from app.repositories.analysis import AnalysisJobRepository
from app.repositories.datasets import DatasetRepository
from app.repositories.experiments import ExperimentRepository
from app.repositories.features import FeatureOperationRepository
from app.services.analytics import AnalyticsService


async def get_db_session() -> AsyncSession:
    async for session in get_session():
        yield session


async def get_dataset_repo(session: AsyncSession = Depends(get_db_session)) -> DatasetRepository:
    return DatasetRepository(session)


async def get_analysis_repo(session: AsyncSession = Depends(get_db_session)) -> AnalysisJobRepository:
    return AnalysisJobRepository(session)


async def get_experiment_repo(session: AsyncSession = Depends(get_db_session)) -> ExperimentRepository:
    return ExperimentRepository(session)


async def get_feature_repo(session: AsyncSession = Depends(get_db_session)) -> FeatureOperationRepository:
    return FeatureOperationRepository(session)


async def get_cache() -> RedisCache:
    await get_redis()
    return RedisCache()


async def get_analytics_service(session: AsyncSession = Depends(get_db_session)) -> AnalyticsService:
    return AnalyticsService(session)

