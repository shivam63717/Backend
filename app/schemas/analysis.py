from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import Field, field_validator

from app.models.entities import AnalysisType, JobStatus
from app.schemas.base import APIModel


class AnalysisRunRequest(APIModel):
    dataset_id: uuid.UUID
    analysis_types: list[AnalysisType]
    options: dict[str, Any] = Field(default_factory=dict)

    @field_validator("analysis_types")
    @classmethod
    def ensure_types(cls, value: list[AnalysisType]) -> list[AnalysisType]:
        if not value:
            raise ValueError("At least one analysis type is required")
        return value


class AnalysisJobOut(APIModel):
    id: uuid.UUID
    dataset_id: uuid.UUID
    type: AnalysisType
    status: JobStatus
    params: dict[str, Any]
    progress_pct: float = 0.0
    submitted_at: datetime | None = Field(default=None, validation_alias="created_at", serialization_alias="submitted_at")
    started_at: datetime | None = None
    finished_at: datetime | None = None
    error_message: str | None = None


class AnalysisResultOut(APIModel):
    id: uuid.UUID
    job_id: uuid.UUID
    summary: dict[str, Any]
    metrics: dict[str, Any]
    visualizations: dict[str, Any]
    created_at: datetime

