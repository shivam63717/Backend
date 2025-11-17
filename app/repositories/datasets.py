from __future__ import annotations

import uuid
from pathlib import Path
from datetime import datetime
from typing import Any, Sequence

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.pagination import Pagination
from app.models.entities import Dataset, DatasetFile
from app.repositories.base import BaseRepository

settings = get_settings()


class DatasetRepository(BaseRepository[Dataset]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Dataset)

    async def paginate(
        self,
        *,
        page: int,
        page_size: int,
        name: str | None = None,
        source: str | None = None,
        updated_from: datetime | None = None,
        updated_to: datetime | None = None,
    ) -> tuple[Sequence[Dataset], Pagination]:
        base_stmt = select(Dataset).where(Dataset.is_deleted.is_(False))

        if name:
            base_stmt = base_stmt.where(func.lower(Dataset.name).contains(name.lower()))
        if source:
            base_stmt = base_stmt.where(Dataset.source == source)
        if updated_from:
            base_stmt = base_stmt.where(Dataset.updated_at >= updated_from)
        if updated_to:
            base_stmt = base_stmt.where(Dataset.updated_at <= updated_to)

        total_stmt = select(func.count()).select_from(base_stmt.subquery())
        total = (await self.session.execute(total_stmt)).scalar_one()

        stmt = (
            base_stmt.options(selectinload(Dataset.files))
            .order_by(Dataset.updated_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        records = (await self.session.execute(stmt)).scalars().all()

        return records, Pagination(page=page, page_size=page_size, total=total)

    async def get_with_files(self, dataset_id: uuid.UUID) -> Dataset | None:
        stmt = (
            select(Dataset)
            .where(Dataset.id == dataset_id, Dataset.is_deleted.is_(False))
            .options(selectinload(Dataset.files))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def soft_delete(self, dataset: Dataset) -> Dataset:
        dataset.is_deleted = True
        return dataset

    async def register_file(self, dataset: Dataset, *, path: str, checksum: str, file_type: str) -> DatasetFile:
        file = DatasetFile(dataset_id=dataset.id, path=path, checksum=checksum, file_type=file_type)
        self.session.add(file)
        await self.session.flush()
        return file

    async def load_dataframe(self, dataset: Dataset, columns: list[str] | None = None) -> pd.DataFrame:
        from app.models.entities import FileStatus

        primary_file = next((file for file in dataset.files if file.status != FileStatus.FAILED), None)
        if not primary_file:
            raise FileNotFoundError("No dataset file registered")
        path = Path(primary_file.path)
        if not path.is_absolute():
            path = settings.base_dir / path
        if not path.exists():
            raise FileNotFoundError(f"Dataset file not found at {path}")
        df = pd.read_csv(path)
        if columns:
            subset = [col for col in columns if col in df.columns]
            df = df[subset]
        return df

