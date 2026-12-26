import asyncio
import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from fastapi.testclient import TestClient

from playfeed.config import Settings
from playfeed.giveaways import URL, GiveawayStore, normalize, refresh
from playfeed.main import create_app

NOW = datetime(2026, 12, 26, 18, tzinfo=UTC)


def sample(ident=1, **kwargs):
    return {"id": ident, "title": "Sample (Steam) Key Giveaway", "type": "Game", "status": "Active",
            "platforms": "PC, Steam", "worth": "$9.99", "published_date": "2026-12-26 12:00:00",
            "end_date": "2026-12-27 12:00:00", "gamerpower_url": "https://www.gamerpower.com/sample",
            **kwargs}


def test_normalize_active_game_only():
    """FG-02: never invent permanent/free-to-play availability; validate and sort."""
    records = [
        sample(), sample(2, title="Other (Epic Games) Giveaway", platforms="PC, Epic Games Store", end_date="N/A",
                         published_date="2026-12-26 13:00:00"),
        sample(), sample(3, end_date="2026-12-25 12:00:00"),
        sample(4, type="Loot"), sample(5, worth="$0.00"), sample(6, status="Expired"),
        sample(7, title="Game Free Weekend"), sample(8, gamerpower_url="https://bad.example/a"),
        sample(9, gamerpower_url="https://www.gamerpower.com/open/sample"),
        sample(10, end_date="broken"), sample(11, published_date="2026-12-27 12:00:00"),
    ]
    result = normalize(records, NOW)
    assert [offer.id for offer in result] == [2, 1]
    assert result[0].title == "Other" and result[0].platforms == ["Epic Games"]
    assert result[0].ends_at is None
    assert result[1].title == "Sample" and result[1].platforms == ["Steam"]
    assert result[1].ends_at == "2026-12-27T12:00:00+00:00"
    assert normalize([], NOW) == []
    with pytest.raises(ValueError):
        normalize({"error": "failure"}, NOW)
    with pytest.raises(ValueError):
        normalize([{"unexpected": True}], NOW)


def test_store_preserves_and_expires(db):
    """FG-01/02: failure preserves a persisted snapshot, expiry and 24h cutoff."""
    store = GiveawayStore(db)
    store.save(normalize([sample(), sample(2, end_date="N/A")], NOW), NOW)
    store.fail("HTTP 503")
    assert len(GiveawayStore(db).read(NOW).items) == 2
    assert store.read(NOW).last_error == "HTTP 503"
    assert len(store.read(NOW + timedelta(hours=19)).items) == 1
    assert store.read(NOW + timedelta(hours=25)).stale
    assert not store.read(NOW + timedelta(hours=25)).items
    store.save([], NOW)
    assert store.read(NOW).last_error is None and not store.read(NOW).items


def test_worker_success_failure_empty_and_bounded(db):
    store = GiveawayStore(db)
    now = datetime.now(UTC)
    payload = sample(published_date=(now - timedelta(hours=1)).isoformat(), end_date=(now + timedelta(hours=1)).isoformat())
    requests = []

    async def run():
        responses = [httpx.Response(200, json=[payload]), httpx.Response(503),
                     httpx.Response(200, content=b"x" * (2 * 1024 * 1024 + 1)), httpx.Response(200, json=[])]
        def handler(request):
            requests.append(str(request.url))
            return responses.pop(0)
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=False) as client:
            await refresh(store, client)
            assert len(store.read().items) == 1
            await refresh(store, client)
            assert store.read().last_error and len(store.read().items) == 1
            await refresh(store, client)
            assert store.read().last_error and len(store.read().items) == 1
            await refresh(store, client)
            assert store.read().last_error is None and store.read().items == []
    asyncio.run(run())
    assert requests == [URL] * 4


def test_api_reads_snapshot_without_upstream(tmp_path, source):
    config = tmp_path / "sources.json"
    config.write_text(json.dumps([source.model_dump()]))
    app = create_app(Settings(db_path=tmp_path / "api.sqlite", sources_path=config, scheduler_enabled=False))
    with TestClient(app) as client:
        assert client.get("/v1/giveaways").json() == {"items": [], "last_success_at": None, "last_error": None, "stale": False}
        now = datetime.now(UTC)
        item = sample(published_date=(now - timedelta(hours=1)).isoformat(), end_date="N/A")
        GiveawayStore(app.state.db).save(normalize([item], now), now)
        assert client.get("/v1/giveaways").json()["items"][0]["url"] == item["gamerpower_url"]
