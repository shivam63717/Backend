from __future__ import annotations

import asyncio
import json
from typing import Any, Awaitable, Callable, TypeVar

from redis.asyncio import Redis

from app.core.config import get_settings
from app.core.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)

_redis_client: Redis | None = None
T = TypeVar("T")


async def get_redis() -> Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
    return _redis_client


async def close_redis() -> None:
    if _redis_client:
        await _redis_client.aclose()


class RedisCache:
    def __init__(self, namespace: str = settings.cache_namespace) -> None:
        self.namespace = namespace

    def key(self, key: str) -> str:
        return f"{self.namespace}:{key}"

    async def get(self, key: str) -> Any | None:
        client = await get_redis()
        payload = await client.get(self.key(key))
        if payload is None:
            return None
        return json.loads(payload)

    async def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        client = await get_redis()
        expires = ttl or settings.cache_default_ttl_seconds
        await client.set(self.key(key), json.dumps(value, default=str), ex=expires)

    async def invalidate(self, key: str) -> None:
        client = await get_redis()
        await client.delete(self.key(key))

    async def cached(
        self,
        *,
        key: str,
        loader: Callable[[], Awaitable[T]],
        ttl: int | None = None,
    ) -> T:
        cached_payload = await self.get(key)
        if cached_payload is not None:
            return cached_payload
        result = await loader()
        await self.set(key, result, ttl)
        return result
