import asyncio
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from typing import Annotated

from fastapi import FastAPI, Query, Request
from fastapi.responses import StreamingResponse

from .collector import scheduler
from .config import Settings, read_sources
from .db import Database
from .models import Feed


async def revision_events(db: Database, poll_seconds: float = 2.0) -> AsyncIterator[str]:
    last = None
    heartbeat = 0.0
    while True:
        revision = await asyncio.to_thread(db.revision)
        if revision != last:
            yield "event: revision\ndata: " + json.dumps({"revision": revision}) + "\n\n"
            last, heartbeat = revision, 0.0
        elif heartbeat >= 15:
            yield ": heartbeat\n\n"
            heartbeat = 0.0
        await asyncio.sleep(poll_seconds)
        heartbeat += poll_seconds


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    db = Database(settings.db_path)
    sources = read_sources(settings.sources_path)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        await asyncio.to_thread(db.initialize)
        task = asyncio.create_task(scheduler(db, sources, settings.interval_seconds)) if settings.scheduler_enabled else None
        try:
            yield
        finally:
            if task:
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task

    app = FastAPI(title="Playfeed API", version="2.0.0", lifespan=lifespan)
    app.state.db = db

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/v1/feed", response_model=Feed)
    def feed(
        request: Request,
        q: Annotated[str, Query(max_length=150)] = "",
        source: Annotated[str | None, Query(max_length=80)] = None,
        offset: Annotated[int, Query(ge=0, le=100000)] = 0,
        limit: Annotated[int, Query(ge=1, le=100)] = 24,
    ) -> Feed:
        return db.feed(sources, q, source, offset, limit)

    @app.get("/v1/events")
    async def events() -> StreamingResponse:
        return StreamingResponse(
            revision_events(db), media_type="text/event-stream",
            headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
        )

    return app


app = create_app()
