import asyncio

import httpx

from playfeed.collector import MAX_BYTES, ingest_all


def test_independent_source_failure_and_conditional_get(db, source, rss):
    """PF-05/ING-01/ING-02: one source failure doesn't block another."""
    broken = source.model_copy(update={"id": "broken", "feed_url": "https://news.example.com/broken"})
    disabled = source.model_copy(update={"id": "disabled", "enabled": False})
    requested = []

    def respond(request):
        requested.append(request)
        if request.url.path == "/broken":
            return httpx.Response(503)
        if request.headers.get("If-None-Match") == '"v1"':
            return httpx.Response(304)
        return httpx.Response(200, content=rss, headers={"ETag": '"v1"'})

    async def test():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            assert await ingest_all(db, [source, broken, disabled], client) == 2
            assert await ingest_all(db, [source], client) == 0

    asyncio.run(test())
    assert len(requested) == 3
    assert db.revision() == 1
    assert db.feed([source, broken], "", None, 0, 24).sources[1].last_error == "HTTP 503"


def test_feed_size_limit(db, source):
    async def test():
        async with httpx.AsyncClient(transport=httpx.MockTransport(
            lambda _: httpx.Response(200, content=b"<" * (MAX_BYTES + 1)),
        )) as client:
            assert await ingest_all(db, [source], client) == 0
    asyncio.run(test())
    assert db.feed([source], "", None, 0, 24).sources[0].last_error == "ValueError"


def test_priority_order_brazil_before_international(db, source, rss):
    sources = [source.model_copy(update={"id": f"source-{i}", "priority": i,
              "feed_url": f"https://news.example.com/feed-{i}", "language": "en" if i == 0 else "pt-BR"})
               for i in range(6)]
    order = []

    def respond(request):
        order.append(request.url.path)
        return httpx.Response(200, content=rss)

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            await ingest_all(db, list(reversed(sources)), client)

    asyncio.run(run())
    assert order == [f"/feed-{i}" for i in (1, 2, 3, 4, 5, 0)]
