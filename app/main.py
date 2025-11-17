from __future__ import annotations

import asyncio

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

from app.api.routes import api_router
from app.core.config import get_settings
from app.core.errors import envelope, register_exception_handlers
from app.core.logging import configure_logging
from app.utils.job_logs import read_job_logs
from app.cache.redis import close_redis

settings = get_settings()
configure_logging(settings.log_level)

app = FastAPI(
    title=settings.project_name,
    version="0.1.0",
    debug=settings.debug,
    docs_url=settings.docs_url,
    openapi_url=settings.openapi_url,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.allowed_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

instrumentator = Instrumentator()

register_exception_handlers(app)
app.include_router(api_router)

if settings.enable_metrics:
    instrumentator.instrument(app).expose(app, endpoint="/metrics")


@app.on_event("shutdown")
async def shutdown_event() -> None:
    await close_redis()


@app.websocket("/ws/jobs/{job_id}")
async def job_logs_socket(websocket: WebSocket, job_id: str) -> None:
    await websocket.accept()
    try:
        while True:
            entries = read_job_logs(job_id)
            await websocket.send_json(envelope(data=entries))
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        return

