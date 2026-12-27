import asyncio
import logging

import httpx

from . import USER_AGENT
from .config import Source
from .db import Database
from .images import ImageCache
from .parser import parse_feed

MAX_BYTES = 8 * 1024 * 1024
logger = logging.getLogger("playfeed.collector")


async def ingest_source(client: httpx.AsyncClient, db: Database, source: Source) -> int:
    if not source.feed_url:
        return 0
    try:
        headers = await asyncio.to_thread(db.conditional_headers, source.id)
        async with asyncio.timeout(25):
            async with client.stream("GET", source.feed_url, headers=headers) as response:
                if response.status_code == 304:
                    return await asyncio.to_thread(db.save_success, source.id, [], not_modified=True)
                response.raise_for_status()
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    body.extend(chunk)
                    if len(body) > MAX_BYTES:
                        raise ValueError("feed exceeds 8 MiB")
                articles = await asyncio.to_thread(parse_feed, bytes(body), source)
                inserted = await asyncio.to_thread(
                    db.save_success, source.id, articles, response.headers.get("etag"),
                    response.headers.get("last-modified"),
                )
        logger.info("source=%s read=%d inserted=%d", source.id, len(articles), inserted)
        return inserted
    except (httpx.HTTPError, TimeoutError, ValueError, SyntaxError) as exc:
        error = type(exc).__name__
        if isinstance(exc, httpx.HTTPStatusError):
            error = f"HTTP {exc.response.status_code}"
        await asyncio.to_thread(db.save_failure, source.id, error)
        logger.warning("source=%s error=%s", source.id, error)
        return 0
    except Exception as exc:
        # A malformed feed (including forbidden XML constructs) must not stop other sources.
        error = type(exc).__name__
        await asyncio.to_thread(db.save_failure, source.id, error)
        logger.warning("source=%s error=%s", source.id, error)
        return 0


async def ingest_all(db: Database, sources: list[Source], client: httpx.AsyncClient | None = None) -> int:
    owned = client is None
    if client is None:
        client = httpx.AsyncClient(
            follow_redirects=False, timeout=httpx.Timeout(20),
            headers={"User-Agent": f"{USER_AGENT} RSS reader", "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml"},
        )
    try:
        # Exact request order: Brazilian sources first, then international fallback.
        # Individual fetches remain bounded by timeout and body size.
        ordered = sorted((source for source in sources if source.enabled), key=lambda s: (s.language != "pt-BR", s.priority))
        total = 0
        for source in ordered:
            total += await ingest_source(client, db, source)
        return total
    finally:
        if owned:
            await client.aclose()


async def scheduler(db: Database, sources: list[Source], interval_seconds: int,
                    image_cache: ImageCache | None = None) -> None:
    while True:
        try:
            added = await ingest_all(db, sources)
            logger.info("ingestion finished; inserted=%d", added)
            if image_cache:
                # Prime only the six carousel highlights, with cache hits being cheap.
                feed = await asyncio.to_thread(db.feed, sources, "", None, 0, 6)
                await asyncio.gather(*(image_cache.get(article.id, "low") for article in feed.items if article.image_url))
        except Exception:
            logger.exception("ingestion loop failed; will retry")
        await asyncio.sleep(interval_seconds)
