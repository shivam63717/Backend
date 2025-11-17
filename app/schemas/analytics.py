from __future__ import annotations

from datetime import date
from typing import Any

from pydantic import BaseModel, Field


class DashboardQuery(BaseModel):
    dataset_id: str | None = None
    experiment_id: str | None = None
    start_date: date | None = None
    end_date: date | None = None


class DashboardPayload(BaseModel):
    kpis: dict[str, float] = Field(default_factory=dict)
    experiments: list[dict[str, Any]] = Field(default_factory=list)
    anomalies: list[dict[str, Any]] = Field(default_factory=list)

