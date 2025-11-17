from __future__ import annotations

import uuid
from typing import Any

from pydantic import Field, field_validator

from app.models.entities import FeatureOperationType, JobStatus
from app.schemas.base import APIModel


class FeatureQueueRequest(APIModel):
    dataset_id: uuid.UUID
    operations: list[FeatureOperationType]
    config: dict[str, Any] = Field(default_factory=dict)

    @field_validator("operations")
    @classmethod
    def not_empty(cls, value: list[FeatureOperationType]) -> list[FeatureOperationType]:
        if not value:
            raise ValueError("At least one operation required")
        return value


class FeatureOperationOut(APIModel):
    id: uuid.UUID
    dataset_id: uuid.UUID
    operation: FeatureOperationType
    status: JobStatus
    config: dict[str, Any]
    output_location: str | None = None
    results: list[dict[str, Any]] = Field(default_factory=list)

