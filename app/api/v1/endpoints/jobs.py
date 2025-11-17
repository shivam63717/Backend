from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends

from app.core.errors import envelope
from app.schemas.jobs import JobLogEntry
from app.utils.job_logs import read_job_logs

router = APIRouter()


@router.get("/{job_id}/logs")
async def job_logs(job_id: uuid.UUID):
    entries = read_job_logs(str(job_id))
    payload = [JobLogEntry.model_validate(entry) for entry in entries]
    return envelope(data=payload, meta={"count": len(payload)})

