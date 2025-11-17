from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api import deps
from app.cache.redis import RedisCache
from app.core.errors import envelope
from app.schemas.analytics import DashboardPayload, DashboardQuery
from app.services.analytics import AnalyticsService

router = APIRouter()


@router.get("/dashboard")
async def dashboard(
    query: DashboardQuery = Depends(),
    service: AnalyticsService = Depends(deps.get_analytics_service),
    cache: RedisCache = Depends(deps.get_cache),
):
    cache_key = f"dashboard:{query.dataset_id}:{query.experiment_id}:{query.start_date}:{query.end_date}"

    async def loader():
        payload = await service.dashboard(
            dataset_id=query.dataset_id,
            experiment_id=query.experiment_id,
            start_date=query.start_date,
            end_date=query.end_date,
        )
        return payload

    data = await cache.cached(key=cache_key, loader=loader)
    return envelope(data=DashboardPayload.model_validate(data))

