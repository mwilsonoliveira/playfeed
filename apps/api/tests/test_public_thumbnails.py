"""IMG-01/02/03: review gate, attribution/backfill and rollout compatibility."""
import json
from pathlib import Path

from fastapi.testclient import TestClient

from playfeed.config import Settings, read_sources
from playfeed.db import Database
from playfeed.main import create_app
from playfeed.parser import parse_feed

LICENSE = "https://creativecommons.org/licenses/by-sa/3.0/"


def reviewed(source):
    return source.model_copy(update={"id": "gameblast", "name": "GameBlast", "allow_thumbnails": True,
        "image_hosts": ["news.example.com"], "public_thumbnail_license": LICENSE})


def feed_with_credit(rss, author):
    return rss.replace(b"<pubDate>Sat", f'<author>{author}</author><description>'.encode()
        + b'&lt;img src="https://news.example.com/cover.png"/&gt;</description><pubDate>Sat', 1)


def test_reviewed_credit_parser_and_nonreviewed_source(source, rss):
    approved = reviewed(source)
    raw = feed_with_credit(rss, "noreply@blogger.com (Pessoa Exemplo)")
    article = parse_feed(raw, approved)[0]
    assert article.author == "Pessoa Exemplo" and article.image_url
    assert parse_feed(feed_with_credit(rss, "noreply@blogger.com"), approved)[0].author is None
    assert parse_feed(raw, source)[0].author is None
    third_party = raw.replace(b"<author>", b'<media:credit xmlns:media="http://search.yahoo.com/mrss/">Outro</media:credit><author>')
    assert parse_feed(third_party, approved)[0].author is None


def test_attribution_migration_refreshes_once_and_revokes(db, source, rss):
    approved = reviewed(source)
    article = parse_feed(feed_with_credit(rss, "Pessoa Exemplo"), approved)[0]
    db.save_success(approved.id, [article], '"old"')
    with db.connection() as conn:
        conn.execute("ALTER TABLE articles DROP COLUMN author")
        conn.execute("UPDATE schema_version SET version=3")
    db.initialize()
    assert db.conditional_headers(approved.id) == {}
    assert db.get_article(article.id).author is None
    assert db.save_success(approved.id, [article], '"new"') == 0
    assert db.get_article(article.id).author == "Pessoa Exemplo"
    db.initialize()
    assert db.conditional_headers(approved.id) == {"If-None-Match": '"new"'}
    db.save_success(approved.id, [article.model_copy(update={"author": None})])
    assert db.get_article(article.id).author is None


def test_production_credit_aware_feed_and_image_gate(tmp_path, db, source, rss, monkeypatch):
    approved = reviewed(source)
    unapproved = source.model_copy(update={"allow_thumbnails": True, "image_hosts": ["news.example.com"]})
    article = parse_feed(feed_with_credit(rss, "Pessoa Exemplo"), approved)[0]
    blocked = article.model_copy(update={"id": "b"*64, "url": "https://news.example.com/other",
        "title": "Not reviewed", "source_id": unapproved.id, "source_name": unapproved.name})
    no_credit = article.model_copy(update={"id": "c"*64, "url": "https://news.example.com/no-credit",
        "title": "Missing credit", "author": None})
    config = tmp_path / "sources.json"
    config.write_text(json.dumps([approved.model_dump(), unapproved.model_dump()]))
    monkeypatch.setattr(Database, "from_settings", classmethod(lambda cls, settings: db))
    settings = Settings(db_path=tmp_path / "ignored.sqlite", sources_path=config, scheduler_enabled=False,
                        turso_url="libsql://fixture.turso.io", turso_token="fixture", turso_read_only=True)
    with TestClient(create_app(settings)) as client:
        db.save_success(approved.id, [article, no_credit])
        db.save_success(unapproved.id, [blocked])
        assert all(not item["image_url"] for item in client.get("/v1/feed").json()["items"])
        data = client.get("/v1/feed?credited_thumbnails=true").json()["items"]
        visible = [item for item in data if item["image_url"]]
        assert len(visible) == 1 and visible[0]["author"] == "Pessoa Exemplo"
        assert visible[0]["thumbnail_license"] == LICENSE
        assert client.get(f"/v1/images/{blocked.id}/card").status_code == 404
        assert client.get(f"/v1/images/{no_credit.id}/card").status_code == 404
        assert client.app.state.images.resolve(article.id) == article.image_url


def test_only_reviewed_source_is_on_public_allowlist():
    sources = read_sources(Path(__file__).parents[1] / "sources.json")
    assert [s.id for s in sources if s.public_thumbnail_license] == ["gameblast"]
