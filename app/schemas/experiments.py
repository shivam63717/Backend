from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import Field

from app.models.entities import ExperimentStatus
from app.schemas.base import APIModel


class ExperimentCreate(APIModel):
    dataset_id: uuid.UUID
    name: str
    algorithm: str
    hyperparameters: dict[str, Any] = Field(default_factory=dict)


class ExperimentUpdate(APIModel):
    name: str | None = None
    algorithm: str | None = None
    hyperparameters: dict[str, Any] | None = None
    status: ExperimentStatus | None = None


class ExperimentOut(APIModel):
    id: uuid.UUID
    dataset_id: uuid.UUID
    name: str
    algorithm: str
    hyperparameters: dict[str, Any]
    status: ExperimentStatus
    started_at: datetime | None = None
    completed_at: datetime | None = None
    runs: list["ExperimentRunOut"] = Field(default_factory=list)


class ExperimentRunOut(APIModel):
    id: uuid.UUID
    experiment_id: uuid.UUID
    fold: int
    metrics: dict[str, Any]
    artifacts: dict[str, Any]
    duration_ms: int

