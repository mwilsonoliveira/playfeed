import asyncio
import io
import json

import httpx
from fastapi.testclient import TestClient
from PIL import Image

from playfeed.config import Settings
from playfeed.images import ImageCache
from playfeed.main import create_app
from playfeed.parser import parse_feed


def sample_png():
    output = io.BytesIO()
    Image.new("RGB", (1600, 800), "lime").save(output, format="PNG")
    return output.getvalue()


def test_all_webp_variants_and_cached_fetch(tmp_path, db, source, rss):
    source = source.model_copy(update={"allow_thumbnails": True, "image_hosts": ["news.example.com"]})
    article = parse_feed(rss, source)[0].model_copy(update={"image_url": "https://news.example.com/art.png"})
    db.save_success(source.id, [article])
    requests = []

    def respond(request):
        requests.append(request.url)
        return httpx.Response(200, content=sample_png(), headers={"content-type": "image/png"})

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            cache = ImageCache(db, [source], tmp_path / "images", client)
            values = await asyncio.gather(*(cache.get(article.id, name) for name in ("low", "card", "hero")))
            for value, width in zip(values, (40, 640, 1280), strict=True):
                with Image.open(io.BytesIO(value)) as image:
                    assert image.format == "WEBP" and image.width == width and image.height == width // 2
            assert await cache.get(article.id, "card") == values[1]
            assert await cache.get("missing", "hero") is None
            assert await cache.get(article.id, "arbitrary") is None
            blocked = ImageCache(db, [source.model_copy(update={"allow_thumbnails": False})],
                                 tmp_path / "images", client)
            assert await blocked.get(article.id, "card") is None
            assert len(requests) == 1
    asyncio.run(run())


def test_failed_image_does_not_refetch_or_follow_redirect(tmp_path, db, source, rss):
    source = source.model_copy(update={"allow_thumbnails": True, "image_hosts": ["news.example.com"]})
    article = parse_feed(rss, source)[0].model_copy(update={"image_url": "https://news.example.com/art.png"})
    db.save_success(source.id, [article])
    requests = []

    def respond(request):
        requests.append(request.url)
        return httpx.Response(302, headers={"location": "https://internal.example/admin"})

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            cache = ImageCache(db, [source], tmp_path / "images", client)
            assert await cache.get(article.id, "low") is None
            assert await cache.get(article.id, "hero") is None
            assert len(requests) == 1
    asyncio.run(run())


def test_image_route_validates_article_id_and_returns_cache(tmp_path, source, rss):
    source = source.model_copy(update={"allow_thumbnails": True, "image_hosts": ["news.example.com"]})
    article = parse_feed(rss, source)[0].model_copy(update={"image_url": "https://news.example.com/art.png"})
    config = tmp_path / "sources.json"
    config.write_text(json.dumps([source.model_dump()]), encoding="utf-8")
    app = create_app(Settings(db_path=tmp_path / "api.sqlite", sources_path=config, scheduler_enabled=False))
    with TestClient(app) as client:
        app.state.db.save_success(source.id, [article])
        # Supply the cache on disk so the route cannot contact the publisher.
        import hashlib

        from playfeed.images import make_variants

        key = hashlib.sha256(article.image_url.encode()).hexdigest()
        app.state.images.write(key, make_variants(sample_png()))
        response = client.get(f"/v1/images/{article.id}/low")
        assert response.status_code == 200
        assert response.headers["content-type"] == "image/webp"
        assert "max-age=86400" in response.headers["cache-control"]
        assert client.get("/v1/images/" + "f" * 64 + "/low").status_code == 404
        assert client.get("/v1/images/abc/low").status_code == 422
