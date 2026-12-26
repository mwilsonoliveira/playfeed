import asyncio
import json

from fastapi.testclient import TestClient

from playfeed.config import Settings
from playfeed.main import create_app, revision_events
from playfeed.parser import parse_feed


def test_api_contract(tmp_path, source, rss):
    """PF-01/PF-03/ING-06: HTTP contract, pagination and validation."""
    config = tmp_path / "sources.json"
    config.write_text(json.dumps([source.model_dump()]), encoding="utf-8")
    app = create_app(Settings(db_path=tmp_path / "api.sqlite", sources_path=config, scheduler_enabled=False))
    with TestClient(app) as client:
        app.state.db.save_success(source.id, parse_feed(rss, source))
        assert client.get("/health").json() == {"status": "ok"}
        response = client.get("/v1/feed?limit=1&source=example")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2 and len(data["items"]) == 1
        assert data["revision"] == 1
        assert client.get("/v1/feed?limit=101").status_code == 422
        assert client.get("/v1/feed?offset=-1").status_code == 422
        assert client.get("/v1/feed?source=missing").json()["total"] == 0


def test_sse_revision_updates(db, source, rss):
    """PF-04/ING-06: persistent, no-op-safe initial and subsequent SSE updates."""
    async def test():
        stream = revision_events(db, poll_seconds=0.001)
        try:
            assert '"revision": 0' in await anext(stream)
            db.save_success(source.id, parse_feed(rss, source))
            assert '"revision": 1' in await asyncio.wait_for(anext(stream), timeout=1)
        finally:
            await stream.aclose()
    asyncio.run(test())
