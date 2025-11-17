from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api import deps
from app.core.errors import envelope
from app.models.entities import Experiment, ExperimentStatus
from app.repositories.experiments import ExperimentRepository
from app.schemas.experiments import ExperimentCreate, ExperimentOut, ExperimentRunOut, ExperimentUpdate
from app.tasks.experiments import run_experiment_task

router = APIRouter()


@router.get("")
async def list_experiments(repo: ExperimentRepository = Depends(deps.get_experiment_repo)):
    experiments = await repo.list_with_runs()
    payload = [ExperimentOut.model_validate(exp) for exp in experiments]
    return envelope(data=payload)


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_experiment(
    payload: ExperimentCreate,
    session: AsyncSession = Depends(deps.get_db_session),
    repo: ExperimentRepository = Depends(deps.get_experiment_repo),
):
    if "target_column" not in payload.hyperparameters:
        raise HTTPException(
            status_code=422,
            detail=envelope(errors=[{"code": "VALIDATION_ERROR", "field": "hyperparameters.target_column", "message": "Target column required"}]),
        )
    experiment = Experiment(
        dataset_id=payload.dataset_id,
        name=payload.name,
        algorithm=payload.algorithm,
        hyperparameters=payload.hyperparameters,
        status=ExperimentStatus.RUNNING,
    )
    session.add(experiment)
    await session.commit()

    run_experiment_task.delay(str(experiment.id))
    return envelope(data=ExperimentOut.model_validate(experiment))


@router.get("/{experiment_id}")
async def get_experiment(experiment_id: uuid.UUID, repo: ExperimentRepository = Depends(deps.get_experiment_repo)):
    experiment = await repo.get_with_runs(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail=envelope(errors=[{"code": "NOT_FOUND", "message": "Experiment not found"}]))
    return envelope(data=ExperimentOut.model_validate(experiment))


@router.patch("/{experiment_id}")
async def update_experiment(
    experiment_id: uuid.UUID,
    payload: ExperimentUpdate,
    repo: ExperimentRepository = Depends(deps.get_experiment_repo),
    session: AsyncSession = Depends(deps.get_db_session),
):
    experiment = await repo.get(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail=envelope(errors=[{"code": "NOT_FOUND", "message": "Experiment not found"}]))
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(experiment, key, value)
    await session.commit()
    return envelope(data=ExperimentOut.model_validate(experiment))


@router.delete("/{experiment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_experiment(
    experiment_id: uuid.UUID,
    repo: ExperimentRepository = Depends(deps.get_experiment_repo),
    session: AsyncSession = Depends(deps.get_db_session),
):
    experiment = await repo.get(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail=envelope(errors=[{"code": "NOT_FOUND", "message": "Experiment not found"}]))
    await repo.delete(experiment)
    await session.commit()
    return envelope()


@router.get("/{experiment_id}/runs")
async def experiment_runs(experiment_id: uuid.UUID, repo: ExperimentRepository = Depends(deps.get_experiment_repo)):
    experiment = await repo.get_with_runs(experiment_id)
    if not experiment:
        raise HTTPException(status_code=404, detail=envelope(errors=[{"code": "NOT_FOUND", "message": "Experiment not found"}]))
    runs = [ExperimentRunOut.model_validate(run) for run in experiment.runs]
    return envelope(data=runs, meta={"count": len(runs)})

