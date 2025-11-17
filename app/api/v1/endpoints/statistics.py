from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException

from app.api import deps
from app.core.errors import envelope
from app.repositories.datasets import DatasetRepository
from app.schemas.statistics import StatisticsSummaryRequest
from app.services import statistics

router = APIRouter()


@router.post("/summary")
async def summary(payload: StatisticsSummaryRequest, repo: DatasetRepository = Depends(deps.get_dataset_repo)):
    dataset = await repo.get_with_files(payload.dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail=envelope(errors=[{"code": "NOT_FOUND", "message": "Dataset not found"}]))

    df = await repo.load_dataframe(dataset, columns=payload.columns)
    metrics = statistics.summarize(df, payload.columns)
    return envelope(data=metrics)

