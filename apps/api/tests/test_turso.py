"""CL-01/02/03/04: isolated Hrana transport exercising production SQL on SQLite."""
import json
import sqlite3
from pathlib import Path

import httpx
import pytest

from playfeed.config import Settings
from playfeed.db import Database
from playfeed.giveaways import GiveawayStore
from playfeed.parser import parse_feed
from playfeed.turso import TursoConnection, TursoError, cloud_url, decode, encode

URL = "libsql://fixture-playfeed.turso.io"
TOKEN = "fixture-secret-do-not-print"


class HranaFixture:
    def __init__(self, path):
        self.path = path
        self.streams = {}
        self.counter = 0
        self.requests = []
        self.sql = []
        self.fail_sql = None

    def handle(self, request):
        assert request.url.scheme == "https"
        assert request.url.path == "/v2/pipeline"
        assert request.headers["authorization"] == f"Bearer {TOKEN}"
        body = json.loads(request.content)
        self.requests.append(body)
        baton = body["baton"]
        if baton is None:
            conn = sqlite3.connect(self.path, isolation_level=None)
        else:
            conn = self.streams.pop(baton)
        results = []
        for operation in body["requests"]:
            if operation["type"] == "close":
                conn.close()
                conn = None
                results.append({"type": "ok", "response": {"type": "close"}})
                continue
            stmt = operation["stmt"]
            sql = stmt["sql"]
            self.sql.append(sql)
            try:
                if self.fail_sql and self.fail_sql in sql:
                    raise sqlite3.OperationalError("injected private error")
                params = ({v["name"]: decode(v["value"]) for v in stmt["named_args"]}
                          if "named_args" in stmt else [decode(v) for v in stmt["args"]])
                cursor = conn.execute(sql, params)
                cols = [{"name": col[0]} for col in cursor.description or []]
                rows = [[encode(value) for value in row] for row in cursor.fetchall()]
                results.append({"type": "ok", "response": {"type": "execute", "result": {
                    "cols": cols, "rows": rows, "affected_row_count": max(cursor.rowcount, 0),
                }}})
            except sqlite3.Error as exc:
                results.append({"type": "error", "error": {"message": str(exc)}})
        self.counter += 1
        baton = str(self.counter) if conn is not None else None
        if conn is not None:
            self.streams[baton] = conn
        return httpx.Response(200, json={"baton": baton, "base_url": None, "results": results})


@pytest.fixture
def remote(tmp_path):
    fixture = HranaFixture(tmp_path / "remote.sqlite")
    with httpx.Client(transport=httpx.MockTransport(fixture.handle)) as client:
        db = Database(tmp_path / "unused.sqlite", URL, TOKEN, client=client)
        db.initialize()
        yield db, fixture, client
        assert not fixture.streams


def test_cloud_settings_fail_closed():
    assert Settings().scheduler_enabled
    with pytest.raises(ValueError):
        Settings(turso_url=URL)
    with pytest.raises(ValueError):
        Settings(turso_url=URL, turso_token=TOKEN, turso_read_only=True)
    assert TOKEN not in repr(Settings(turso_url=URL, turso_token=TOKEN, scheduler_enabled=False))
    assert cloud_url(URL) == "https://fixture-playfeed.turso.io"
    for url in ("http://fixture.turso.io", "https://fixture.turso.io.evil.com", "libsql://secret@x.turso.io"):
        with pytest.raises(ValueError):
            cloud_url(url)


def test_remote_roundtrip_and_batched_transactions(remote, source, rss):
    db, fixture, client = remote
    articles = parse_feed(rss, source)
    articles[0] = articles[0].model_copy(update={"title": "ÉPOCA dos jogos"})
    assert db.save_success(source.id, articles, '"one"') == 2
    assert db.save_success(source.id, articles, '"one"') == 0
    assert db.revision() == 1
    assert db.feed([source], "época", None, 0, 24).items[0].title == "ÉPOCA dos jogos"
    assert db.conditional_headers(source.id) == {"If-None-Match": '"one"'}
    assert any(len(r["requests"]) > 1 for r in fixture.requests)
    assert not db.path.exists()
    assert not any("journal_mode" in sql or "user_version" in sql for sql in fixture.sql)
    reader = Database(Path("unused"), URL, TOKEN, read_only=True, client=client)
    fixture.sql.clear()
    reader.initialize()
    assert reader.feed([source], "", None, 0, 24).total == 2
    count = len(fixture.sql)
    assert reader.feed([source], "", None, 0, 24).total == 2
    assert len(fixture.sql) == count
    assert reader.shared_revision() == 1
    count = len(fixture.sql)
    assert reader.shared_revision() == 1
    assert len(fixture.sql) == count
    assert not any(sql.startswith(("CREATE", "INSERT", "UPDATE", "ALTER")) for sql in fixture.sql)


def test_remote_batch_error_rolls_back(remote, source, rss):
    db, fixture, _ = remote
    # Inserts succeeded, but source status fails; transaction must not commit partial news.
    fixture.fail_sql = "INSERT INTO source_state"
    with pytest.raises(TursoError, match="Remote SQL statement failed"):
        db.save_success(source.id, parse_feed(rss, source))
    fixture.fail_sql = None
    assert db.feed([source], "", None, 0, 24).total == 0
    assert db.revision() == 0
    assert "ROLLBACK" in fixture.sql
    assert not fixture.streams


def test_remote_giveaways_preserve_success(remote):
    from datetime import UTC, datetime

    db, _, _ = remote
    store = GiveawayStore(db)
    when = datetime.now(UTC)
    store.save([], when)
    store.fail("temporary failure")
    result = store.read(when)
    assert result.items == []
    assert result.last_success_at == when.isoformat(timespec="seconds")
    assert result.last_error == "temporary failure"


def test_remote_transport_error_does_not_expose_token():
    def handler(request):
        return httpx.Response(403, text=TOKEN)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(TursoError) as error:
            with TursoConnection(URL, TOKEN, client) as conn:
                conn.execute("SELECT 1")
        assert TOKEN not in str(error.value)
        assert error.value.__cause__ is None


def test_local_old_rows_unicode_search_backfill(db, source, rss):
    article = parse_feed(rss, source)[0].model_copy(update={"title": "AÇÃO E RPG"})
    db.save_success(source.id, [article])
    with db.connection() as conn:
        conn.execute("UPDATE articles SET search_title='', search_source=''")
    db.initialize()
    assert db.feed([source], "ação", None, 0, 24).items[0].title == "AÇÃO E RPG"


def test_remote_revision_change_invalidates_cached_feed(remote, source, rss, monkeypatch):
    import playfeed.db as module

    writer, _, client = remote
    clock = [100.0]
    monkeypatch.setattr(module, "monotonic", lambda: clock[0])
    reader = Database(Path("unused"), URL, TOKEN, read_only=True, client=client)
    reader.initialize()
    assert reader.shared_revision() == 0
    assert reader.feed([source], "", None, 0, 24).total == 0
    writer.save_success(source.id, parse_feed(rss, source))
    clock[0] += 16
    assert reader.shared_revision() == 1
    assert reader.feed([source], "", None, 0, 24).total == 2


def test_cloud_serving_requires_initialized_schema(tmp_path):
    fixture = HranaFixture(tmp_path / "new.sqlite")
    with httpx.Client(transport=httpx.MockTransport(fixture.handle)) as client:
        reader = Database(Path("unused"), URL, TOKEN, read_only=True, client=client)
        with pytest.raises(TursoError):
            reader.initialize()
        assert not any(sql.startswith(("CREATE", "INSERT", "UPDATE", "ALTER")) for sql in fixture.sql)


def test_one_shot_runs_both_collectors_even_if_news_fails(db, tmp_path, monkeypatch):
    import asyncio

    import playfeed.refresh as module

    calls = []

    async def ingest(*args):
        calls.append("news")
        raise RuntimeError("fixture failed")

    async def offers(*args):
        calls.append("offers")

    monkeypatch.setattr(module, "ingest_all", ingest)
    monkeypatch.setattr(module, "refresh", offers)
    monkeypatch.setattr(module, "read_sources", lambda _: [])
    with pytest.raises(RuntimeError, match="fixture failed"):
        asyncio.run(module.collect(db, Settings(db_path=tmp_path / "local")))
    assert calls == ["news", "offers"]


def test_cloud_reader_can_serve_v3_during_attribution_migration(remote, source, rss):
    writer, _, client = remote
    article = parse_feed(rss, source)[0]
    writer.save_success(source.id, [article])
    with writer.connection() as conn:
        conn.execute("ALTER TABLE articles DROP COLUMN image_credit")
        conn.execute("ALTER TABLE articles DROP COLUMN author")
        conn.execute("UPDATE schema_version SET version=3")
    reader = Database(Path("unused"), URL, TOKEN, read_only=True, client=client)
    reader.initialize()
    assert reader.feed([source], "", None, 0, 24).items[0].author is None
    writer.initialize()
    assert writer.get_article(article.id).title == article.title
    with writer.connection() as conn:
        assert conn.execute("SELECT version FROM schema_version").fetchone()[0] == 5
