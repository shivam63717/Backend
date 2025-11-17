from __future__ import annotations

import uuid
from datetime import datetime

from app.schemas.base import APIModel


class JobLogEntry(APIModel):
    job_id: uuid.UUID
    level: str
    message: str
    timestamp: datetime
    context: dict[str, str] | None = None

