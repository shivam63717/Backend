from __future__ import annotations

import asyncio
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.db.session import SessionLocal
from app.models.entities import FeatureResult, JobStatus
from app.repositories.datasets import DatasetRepository
from app.repositories.features import FeatureOperationRepository
from app.services.features import build_feature_pipeline, feature_metrics
from app.workers.celery_app import celery_app
from app.utils.job_logs import append_job_log

logger = get_logger(__name__)


@celery_app.task(name="features.run", bind=True)
def run_feature_task(self, operation_id: str) -> str:
    asyncio.run(_execute(uuid.UUID(operation_id)))
    return operation_id


async def _execute(operation_id: uuid.UUID) -> None:
    async with SessionLocal() as session:
        feature_repo = FeatureOperationRepository(session)
        dataset_repo = DatasetRepository(session)

        operation = await feature_repo.get_with_results(operation_id)
        if not operation:
            logger.error("Feature operation missing", operation_id=str(operation_id))
            return

        dataset = await dataset_repo.get_with_files(operation.dataset_id)
        df = await dataset_repo.load_dataframe(dataset)

        try:
            pipeline, transformed = build_feature_pipeline(df)
            metrics = feature_metrics(transformed)
            preview = transformed.head(10).to_dict(orient="records")

            result = FeatureResult(operation_id=operation.id, preview={"rows": preview}, metrics=metrics)
            session.add(result)
            operation.status = JobStatus.SUCCEEDED
            operation.output_location = f"memory://feature/{operation.id}"
            await session.commit()
            append_job_log(str(operation.id), level="info", message="Feature pipeline finished")
        except Exception as exc:  # pragma: no cover
            operation.status = JobStatus.FAILED
            await session.commit()
            append_job_log(str(operation.id), level="error", message="Feature pipeline failed", error=str(exc))
            logger.exception("Feature pipeline failed", operation_id=str(operation.id))

