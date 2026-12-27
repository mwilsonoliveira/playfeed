import asyncio
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from typing import Annotated, Literal

import httpx
from fastapi import FastAPI, Path, Query, Request, Response
from fastapi.responses import StreamingResponse

from . import USER_AGENT, __version__
from .collector import scheduler
from .config import Settings, read_sources
from .db import Database
from .giveaways import GiveawayFeed, GiveawayStore, giveaway_scheduler
from .images import ImageCache
from .models import Feed


async def revision_events(db: Database, poll_seconds: float = 2.0) -> AsyncIterator[str]:
    last = None
    heartbeat = 0.0
    while True:
        revision = await asyncio.to_thread(db.shared_revision)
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
    db = Database.from_settings(settings)
    sources = read_sources(settings.sources_path)
    if settings.turso_read_only:
        sources = [source.model_copy(update={
            "allow_thumbnails": settings.thumbnails_enabled and source.allow_thumbnails and (
                settings.thumbnail_policy == "publisher-feed" or bool(source.public_thumbnail_license)
            ),
            "require_thumbnail_credit": bool(source.public_thumbnail_license),
        }) for source in sources]
    elif not settings.thumbnails_enabled:
        sources = [source.model_copy(update={"allow_thumbnails": False}) for source in sources]
    no_thumbnail_sources = [source.model_copy(update={"allow_thumbnails": False}) for source in sources]
    giveaways = GiveawayStore(db)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        await asyncio.to_thread(db.initialize)
        image_client = httpx.AsyncClient(timeout=12, follow_redirects=False,
                                         headers={"User-Agent": f"{USER_AGENT} RSS thumbnail reader"})
        _app.state.images = ImageCache(db, sources, settings.db_path.parent / "image-cache", image_client)
        task = asyncio.create_task(scheduler(db, sources, settings.interval_seconds, _app.state.images)) if settings.scheduler_enabled else None
        offers_task = asyncio.create_task(giveaway_scheduler(giveaways, settings.interval_seconds)) if settings.scheduler_enabled else None
        try:
            yield
        finally:
            for worker in (task, offers_task):
                if worker:
                    worker.cancel()
            for worker in (task, offers_task):
                if worker:
                    with suppress(asyncio.CancelledError):
                        await worker
            await image_client.aclose()

    app = FastAPI(title="Playfeed API", version=__version__, lifespan=lifespan)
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
        credited_thumbnails: bool = False,
    ) -> Feed:
        configured_sources = sources if credited_thumbnails or not settings.turso_read_only else no_thumbnail_sources
        return db.feed(configured_sources, q, source, offset, limit)

    @app.get("/v1/images/{article_id}/{variant}", response_class=Response)
    async def image(
        request: Request,
        article_id: Annotated[str, Path(pattern=r"^[a-f0-9]{64}$")],
        variant: Literal["low", "card", "hero"],
    ) -> Response:
        data = await request.app.state.images.get(article_id, variant)
        if data is None:
            return Response(status_code=404, headers={"Cache-Control": "public, max-age=300"})
        return Response(content=data, media_type="image/webp", headers={
            "Cache-Control": "public, max-age=86400, stale-while-revalidate=604800",
            "X-Content-Type-Options": "nosniff",
        })

    @app.get("/v1/giveaways", response_model=GiveawayFeed)
    def free_games() -> GiveawayFeed:
        return giveaways.read()

    @app.get("/v1/events")
    async def events() -> StreamingResponse:
        return StreamingResponse(
            revision_events(db), media_type="text/event-stream",
            headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
        )

    return app


app = create_app()
