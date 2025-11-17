from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api import deps
from app.core.errors import envelope
from app.core.pagination import pagination_params
from app.models.entities import Dataset, DatasetFile
from app.repositories.datasets import DatasetRepository
from app.schemas.dataset import DatasetCreate, DatasetFileBase, DatasetFileCreate, DatasetOut, DatasetUpdate
from app.services import statistics

router = APIRouter()


@router.get("")
async def list_datasets(
    name: str | None = None,
    source: str | None = None,
    updated_from: datetime | None = None,
    updated_to: datetime | None = None,
    pagination: tuple[int, int] = Depends(pagination_params),
    repo: DatasetRepository = Depends(deps.get_dataset_repo),
):
    page, page_size = pagination
    datasets, meta = await repo.paginate(page=page, page_size=page_size, name=name, source=source, updated_from=updated_from, updated_to=updated_to)
    payload = [DatasetOut.model_validate(dataset) for dataset in datasets]
    return envelope(data=payload, meta={"pagination": meta.meta()})


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_dataset(
    dataset_in: DatasetCreate,
    session: AsyncSession = Depends(deps.get_db_session),
    repo: DatasetRepository = Depends(deps.get_dataset_repo),
):
    dataset = Dataset(
        name=dataset_in.name,
        description=dataset_in.description,
        schema=dataset_in.data_schema,
        row_count=dataset_in.row_count,
        source=dataset_in.source,
    )
    session.add(dataset)
    await session.flush()

    for file in dataset_in.files:
        await repo.register_file(dataset, path=file.path, checksum=file.checksum, file_type=file.file_type)

    await session.commit()
    return envelope(data=DatasetOut.model_validate(dataset))


@router.get("/{dataset_id}")
async def get_dataset(dataset_id: uuid.UUID, repo: DatasetRepository = Depends(deps.get_dataset_repo)):
    dataset = await repo.get_with_files(dataset_id)
    if not dataset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=envelope(errors=[{"code": "NOT_FOUND", "message": "Dataset not found"}]))
    df = await repo.load_dataframe(dataset)
    stats_summary = statistics.summarize(df)
    payload = DatasetOut.model_validate(dataset)
    payload.stats_summary = stats_summary["descriptive"]
    return envelope(data=payload)


@router.put("/{dataset_id}")
async def update_dataset(
    dataset_id: uuid.UUID,
    dataset_in: DatasetUpdate,
    repo: DatasetRepository = Depends(deps.get_dataset_repo),
    session: AsyncSession = Depends(deps.get_db_session),
):
    dataset = await repo.get_with_files(dataset_id)
    if not dataset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=envelope(errors=[{"code": "NOT_FOUND", "message": "Dataset not found"}]))

    updated_fields = dataset_in.model_dump(exclude_unset=True)
    schema_update = updated_fields.pop("data_schema", None)
    for field, value in updated_fields.items():
        setattr(dataset, field, value)
    if schema_update is not None:
        dataset.schema = schema_update

    await session.commit()
    return envelope(data=DatasetOut.model_validate(dataset))


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_dataset(dataset_id: uuid.UUID, repo: DatasetRepository = Depends(deps.get_dataset_repo), session: AsyncSession = Depends(deps.get_db_session)):
    dataset = await repo.get_with_files(dataset_id)
    if not dataset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=envelope(errors=[{"code": "NOT_FOUND", "message": "Dataset not found"}]))
    await repo.soft_delete(dataset)
    await session.commit()
    return envelope(data=None)


@router.post("/{dataset_id}/files", status_code=status.HTTP_201_CREATED)
async def register_file(
    dataset_id: uuid.UUID,
    file_in: DatasetFileCreate,
    repo: DatasetRepository = Depends(deps.get_dataset_repo),
    session: AsyncSession = Depends(deps.get_db_session),
):
    dataset = await repo.get_with_files(dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail=envelope(errors=[{"code": "NOT_FOUND", "message": "Dataset not found"}]))

    dataset_file = await repo.register_file(dataset, path=file_in.path, checksum=file_in.checksum, file_type=file_in.file_type)
    await session.commit()
    return envelope(data={"file": DatasetFileBase.model_validate(dataset_file)})


@router.get("/{dataset_id}/files")
async def list_files(dataset_id: uuid.UUID, repo: DatasetRepository = Depends(deps.get_dataset_repo)):
    dataset = await repo.get_with_files(dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail=envelope(errors=[{"code": "NOT_FOUND", "message": "Dataset not found"}]))
    return envelope(data=[{"id": file.id, "path": file.path, "status": file.status.value} for file in dataset.files])

