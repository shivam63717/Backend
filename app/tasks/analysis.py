from __future__ import annotations

import asyncio
import uuid
from datetime import datetime

from app.core.logging import get_logger
from app.db.session import SessionLocal
from app.models.entities import AnalysisJob, AnalysisResult, JobStatus
from app.repositories.analysis import AnalysisJobRepository
from app.repositories.datasets import DatasetRepository
from app.services.analysis import AnalysisOrchestrator
from app.workers.celery_app import celery_app
from app.utils.job_logs import append_job_log

logger = get_logger(__name__)


@celery_app.task(name="analysis.run", bind=True)
def run_analysis_task(self, job_id: str) -> str:
    asyncio.run(_execute(uuid.UUID(job_id)))
    return job_id


async def _execute(job_id: uuid.UUID) -> None:
    async with SessionLocal() as session:
        job_repo = AnalysisJobRepository(session)
        dataset_repo = DatasetRepository(session)
        job = await job_repo.get(job_id)
        if not job:
            logger.error("Analysis job missing", job_id=str(job_id))
            return

        dataset = await dataset_repo.get_with_files(job.dataset_id)
        if not dataset:
            logger.error("Dataset not found for job", job_id=str(job_id))
            return

        try:
            job.status = JobStatus.RUNNING
            job.started_at = job.started_at or job.created_at
            await session.commit()
            append_job_log(str(job.id), level="info", message="Analysis job started", dataset=str(job.dataset_id))

            orchestrator = AnalysisOrchestrator(dataset_repo.load_dataframe)
            payload = await orchestrator.run(dataset, analysis_types=[job.type], options=job.params)

            result = AnalysisResult(job_id=job.id, summary=payload.get("summary", {}), metrics=payload.get("metrics", {}), visualizations=payload.get("visualizations", {}))
            session.add(result)
            job.status = JobStatus.SUCCEEDED
            job.progress_pct = 1.0
            job.finished_at = datetime.utcnow()
            await session.commit()
            append_job_log(str(job.id), level="info", message="Analysis job completed")
        except Exception as exc:  # pragma: no cover - failure path
            job.status = JobStatus.FAILED
            job.error_message = str(exc)
            job.finished_at = datetime.utcnow()
            await session.commit()
            append_job_log(str(job.id), level="error", message="Analysis job failed", error=str(exc))
            logger.exception("Analysis job failed", job_id=str(job.id))

