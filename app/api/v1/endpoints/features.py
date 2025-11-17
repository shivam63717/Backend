from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api import deps
from app.core.errors import envelope
from app.models.entities import FeatureOperation, JobStatus
from app.repositories.datasets import DatasetRepository
from app.repositories.features import FeatureOperationRepository
from app.schemas.features import FeatureOperationOut, FeatureQueueRequest
from app.tasks.features import run_feature_task

router = APIRouter()


@router.post("/queue", status_code=status.HTTP_202_ACCEPTED)
async def queue_feature_operation(
    payload: FeatureQueueRequest,
    session: AsyncSession = Depends(deps.get_db_session),
    dataset_repo: DatasetRepository = Depends(deps.get_dataset_repo),
):
    dataset = await dataset_repo.get_with_files(payload.dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail=envelope(errors=[{"code": "NOT_FOUND", "message": "Dataset not found"}]))

    operations: list[FeatureOperation] = []
    for operation_type in payload.operations:
        operation = FeatureOperation(dataset_id=dataset.id, operation=operation_type, status=JobStatus.QUEUED, config=payload.config)
        session.add(operation)
        operations.append(operation)
    await session.commit()

    for operation in operations:
        run_feature_task.delay(str(operation.id))

    data = [FeatureOperationOut.model_validate(operation) for operation in operations]
    return envelope(data=data, meta={"count": len(data)})


@router.get("/{operation_id}")
async def get_operation(operation_id: uuid.UUID, repo: FeatureOperationRepository = Depends(deps.get_feature_repo)):
    operation = await repo.get_with_results(operation_id)
    if not operation:
        raise HTTPException(status_code=404, detail=envelope(errors=[{"code": "NOT_FOUND", "message": "Operation not found"}]))
    payload = FeatureOperationOut.model_validate(operation)
    payload.results = [result.metrics for result in operation.results]
    return envelope(data=payload)

