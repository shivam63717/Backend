from __future__ import annotations

import json
from datetime import datetime

from redis import Redis

from app.core.config import get_settings

settings = get_settings()
_redis = Redis.from_url(settings.redis_url, decode_responses=True)


def append_job_log(job_id: str, *, level: str, message: str, **context) -> None:
    entry = {
        "job_id": job_id,
        "level": level,
        "message": message,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "context": context,
    }
    _redis.rpush(f"job_logs:{job_id}", json.dumps(entry))
    _redis.ltrim(f"job_logs:{job_id}", -200, -1)


def read_job_logs(job_id: str) -> list[dict]:
    entries = _redis.lrange(f"job_logs:{job_id}", 0, -1)
    return [json.loads(entry) for entry in entries]

