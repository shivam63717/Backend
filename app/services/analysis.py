from __future__ import annotations

from app.models.entities import AnalysisType
from app.services import data_quality, statistics, time_series


class AnalysisOrchestrator:
    def __init__(self, dataframe_loader) -> None:
        self.dataframe_loader = dataframe_loader

    async def run(self, dataset, *, columns: list[str] | None = None, analysis_types: list[AnalysisType] | None = None, options: dict | None = None) -> dict:
        options = options or {}
        analysis_types = analysis_types or [AnalysisType.DESCRIPTIVE]

        df = await self.dataframe_loader(dataset, columns=columns)
        payload: dict[str, dict] = {"metrics": {}, "summary": {}, "visualizations": {}}

        needs_summary = any(
            analysis in analysis_types
            for analysis in (AnalysisType.DESCRIPTIVE, AnalysisType.CORRELATION, AnalysisType.DISTRIBUTION)
        )
        if needs_summary:
            summary = statistics.summarize(df, columns)
            payload["summary"] = {
                "columns": list(df.columns),
                "row_count": len(df),
            }
            if AnalysisType.DESCRIPTIVE in analysis_types:
                payload["metrics"]["descriptive"] = summary["descriptive"]
            if AnalysisType.CORRELATION in analysis_types:
                payload["metrics"]["correlations"] = summary["correlations"]
            if AnalysisType.DISTRIBUTION in analysis_types:
                payload["visualizations"]["distribution"] = summary["distribution"]

        if AnalysisType.QUALITY in analysis_types:
            payload["metrics"]["quality"] = data_quality.evaluate_quality(df)

        if AnalysisType.TIMESERIES in analysis_types and options.get("timeseries"):
            ts_config = options["timeseries"]
            payload["metrics"]["timeseries"] = time_series.analyze_timeseries(
                df, timestamp_col=ts_config["timestamp"], value_col=ts_config["value"]
            )

        return payload

