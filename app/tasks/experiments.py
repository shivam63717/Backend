from __future__ import annotations

import asyncio
import uuid

from app.core.logging import get_logger
from app.db.session import SessionLocal
from app.models.entities import ExperimentRun, ExperimentStatus
from app.repositories.datasets import DatasetRepository
from app.repositories.experiments import ExperimentRepository, ExperimentRunRepository
from app.services.experiments import run_experiment
from app.workers.celery_app import celery_app
from app.utils.job_logs import append_job_log

logger = get_logger(__name__)


@celery_app.task(name="experiments.run", bind=True)
def run_experiment_task(self, experiment_id: str) -> str:
    asyncio.run(_execute(uuid.UUID(experiment_id)))
    return experiment_id


async def _execute(experiment_id: uuid.UUID) -> None:
    async with SessionLocal() as session:
        experiment_repo = ExperimentRepository(session)
        dataset_repo = DatasetRepository(session)
        run_repo = ExperimentRunRepository(session)

        experiment = await experiment_repo.get_with_runs(experiment_id)
        if not experiment:
            logger.error("Experiment missing", experiment_id=str(experiment_id))
            return

        dataset = await dataset_repo.get_with_files(experiment.dataset_id)
        df = await dataset_repo.load_dataframe(dataset)

        target_column = experiment.hyperparameters.get("target_column")
        if not target_column:
            logger.error("Target column missing", experiment_id=str(experiment_id))
            return

        try:
            result = run_experiment(df, target_column, experiment.algorithm, experiment.hyperparameters)
            run = ExperimentRun(
                experiment_id=experiment.id,
                fold=len(experiment.runs) + 1,
                metrics=result["metrics"],
                artifacts=result["artifacts"],
                duration_ms=result["duration_ms"],
            )
            session.add(run)
            experiment.status = ExperimentStatus.COMPLETED
            await session.commit()
            append_job_log(str(experiment.id), level="info", message="Experiment completed", duration_ms=result["duration_ms"])
        except Exception as exc:  # pragma: no cover
            experiment.status = ExperimentStatus.FAILED
            await session.commit()
            append_job_log(str(experiment.id), level="error", message="Experiment failed", error=str(exc))
            logger.exception("Experiment failed", experiment_id=str(experiment_id))

