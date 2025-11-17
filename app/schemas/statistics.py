from __future__ import annotations

import uuid
from typing import Any

from pydantic import Field

from app.schemas.base import APIModel


class StatisticsSummaryRequest(APIModel):
    dataset_id: uuid.UUID
    columns: list[str] | None = None
    options: dict[str, Any] = Field(default_factory=dict)


class StatisticsSummaryResponse(APIModel):
    descriptive: dict[str, Any]
    distribution: dict[str, Any]
    correlations: dict[str, Any]

