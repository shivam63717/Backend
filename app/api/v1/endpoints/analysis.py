from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api import deps
from app.core.errors import envelope
from app.models.entities import AnalysisJob, AnalysisType, JobStatus
from app.repositories.analysis import AnalysisJobRepository
from app.repositories.datasets import DatasetRepository
from app.schemas.analysis import AnalysisJobOut, AnalysisResultOut, AnalysisRunRequest
from app.tasks.analysis import run_analysis_task

router = APIRouter()


@router.post("/run", status_code=status.HTTP_202_ACCEPTED)
async def run_analysis(
    payload: AnalysisRunRequest,
    session: AsyncSession = Depends(deps.get_db_session),
    dataset_repo: DatasetRepository = Depends(deps.get_dataset_repo),
    job_repo: AnalysisJobRepository = Depends(deps.get_analysis_repo),
):
    dataset = await dataset_repo.get_with_files(payload.dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail=envelope(errors=[{"code": "NOT_FOUND", "message": "Dataset not found"}]))

    jobs: list[AnalysisJob] = []
    for analysis_type in payload.analysis_types:
        job = AnalysisJob(dataset_id=dataset.id, type=analysis_type, status=JobStatus.QUEUED, params=payload.options)
        session.add(job)
        jobs.append(job)
    await session.commit()

    for job in jobs:
        run_analysis_task.delay(str(job.id))

    job_payload = [AnalysisJobOut.model_validate(job) for job in jobs]
    return envelope(data=job_payload, meta={"poll_after_seconds": 5})


@router.get("/jobs/{job_id}")
async def job_status(job_id: uuid.UUID, repo: AnalysisJobRepository = Depends(deps.get_analysis_repo)):
    job = await repo.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=envelope(errors=[{"code": "NOT_FOUND", "message": "Job not found"}]))
    return envelope(data=AnalysisJobOut.model_validate(job))


@router.get("/jobs/{job_id}/results")
async def job_results(job_id: uuid.UUID, repo: AnalysisJobRepository = Depends(deps.get_analysis_repo)):
    job = await repo.get_with_results(job_id)
    if not job or not job.results:
        raise HTTPException(status_code=404, detail=envelope(errors=[{"code": "NOT_FOUND", "message": "Results not found"}]))
    results = [AnalysisResultOut.model_validate(result) for result in job.results]
    return envelope(data={"job": AnalysisJobOut.model_validate(job), "results": results})

