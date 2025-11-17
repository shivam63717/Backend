from __future__ import annotations

from datetime import date, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import AnalysisJob, AnalysisResult, Dataset, Experiment, ExperimentRun


class AnalyticsService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def dashboard(self, *, dataset_id: str | None = None, experiment_id: str | None = None, start_date: date | None = None, end_date: date | None = None) -> dict[str, Any]:
        dataset_filters = [Dataset.is_deleted.is_(False)]
        if dataset_id:
            dataset_filters.append(Dataset.id == dataset_id)
        datasets_stmt = select(func.count()).select_from(Dataset).where(*dataset_filters)
        dataset_count = (await self.session.execute(datasets_stmt)).scalar_one()

        experiment_filters = []
        if dataset_id:
            experiment_filters.append(Experiment.dataset_id == dataset_id)
        experiments_stmt = select(func.count()).select_from(Experiment).where(*experiment_filters)
        experiment_count = (await self.session.execute(experiments_stmt)).scalar_one()

        runs_stmt = select(func.count()).select_from(ExperimentRun)
        if experiment_id:
            runs_stmt = runs_stmt.where(ExperimentRun.experiment_id == experiment_id)
        run_count = (await self.session.execute(runs_stmt)).scalar_one()

        metrics_filters = []
        if dataset_id:
            metrics_filters.append(AnalysisJob.dataset_id == dataset_id)
        if start_date:
            metrics_filters.append(AnalysisResult.created_at >= datetime.combine(start_date, datetime.min.time()))
        if end_date:
            metrics_filters.append(AnalysisResult.created_at <= datetime.combine(end_date, datetime.max.time()))

        metrics_stmt = (
            select(func.coalesce(func.jsonb_agg(AnalysisResult.metrics), func.jsonb_build_array()))
            .select_from(AnalysisResult)
            .join(AnalysisJob, AnalysisResult.job_id == AnalysisJob.id)
        )
        if metrics_filters:
            metrics_stmt = metrics_stmt.where(*metrics_filters)

        metrics = (await self.session.execute(metrics_stmt)).scalar_one()

        return {
            "kpis": {
                "datasets": dataset_count,
                "experiments": experiment_count,
                "experiment_runs": run_count,
            },
            "metrics_rollup": metrics or [],
        }

