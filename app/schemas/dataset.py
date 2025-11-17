from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import Field, field_validator

from app.models.entities import DatasetSource, FileStatus
from app.schemas.base import APIModel


class DatasetFileBase(APIModel):
    id: uuid.UUID
    path: str
    checksum: str
    file_type: str
    status: FileStatus
    ingested_at: datetime | None = None


class DatasetFileCreate(APIModel):
    path: str
    checksum: str
    file_type: str = "csv"

    @field_validator("path")
    @classmethod
    def validate_path(cls, value: str) -> str:
        if not value:
            raise ValueError("File path is required")
        return value


class DatasetBase(APIModel):
    name: str
    description: str = ""
    data_schema: dict[str, Any] = Field(default_factory=dict, alias="schema")
    row_count: int = 0
    source: DatasetSource = DatasetSource.INTERNAL

    @property
    def schema(self) -> dict[str, Any]:
        return self.data_schema


class DatasetCreate(DatasetBase):
    files: list[DatasetFileCreate] = Field(default_factory=list)


class DatasetUpdate(APIModel):
    name: str | None = None
    description: str | None = None
    data_schema: dict[str, Any] | None = Field(default=None, alias="schema")
    row_count: int | None = None
    source: DatasetSource | None = None


class DatasetOut(DatasetBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    files: list[DatasetFileBase] = Field(default_factory=list)
    stats_summary: dict[str, Any] | None = None

