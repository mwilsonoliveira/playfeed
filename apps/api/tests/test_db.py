from playfeed.parser import parse_feed


def test_persistence_and_deduplication(db, source, rss):
    """ING-03/PF-05: atomic additions and persistent revision."""
    articles = parse_feed(rss, source)
    assert db.save_success(source.id, articles, '"one"', "date") == 2
    assert db.save_success(source.id, articles, '"one"', "date") == 0
    assert db.revision() == 1
    feed = db.feed([source], "", None, 0, 1)
    assert feed.total == 2 and feed.items[0].title == "Demo & test"
    assert feed.revision == 1
    assert feed.last_success_at
    assert db.conditional_headers(source.id) == {"If-None-Match": '"one"', "If-Modified-Since": "date"}
    assert db.feed([source], "", None, 1, 1).items[0].title == "Older article"


def test_filters_and_disabled_source(db, source, rss):
    """PF-03: filters and SQL wildcard escaping."""
    db.save_success(source.id, parse_feed(rss, source))
    assert db.feed([source], "DEMO", source.id, 0, 20).total == 1
    assert db.feed([source], "%", None, 0, 20).total == 0
    assert db.feed([source], "", "missing", 0, 20).total == 0
    assert db.feed([source.model_copy(update={"enabled": False})], "", None, 0, 20).total == 0


def test_failure_preserves_news_and_304_clears_error(db, source, rss):
    """ING-05: source errors preserve the last good snapshot."""
    db.save_success(source.id, parse_feed(rss, source), '"one"')
    before = db.feed([source], "", None, 0, 24)
    db.save_failure(source.id, "HTTP 503")
    failed = db.feed([source], "", None, 0, 24)
    assert failed.items == before.items
    assert failed.last_success_at == before.last_success_at
    assert failed.sources[0].last_error == "HTTP 503"
    assert db.save_success(source.id, [], not_modified=True) == 0
    assert db.feed([source], "", None, 0, 24).sources[0].last_error is None
    assert db.conditional_headers(source.id)["If-None-Match"] == '"one"'


def test_exact_title_priority_brazil_first_and_pagination(db, source, rss):
    """BR-01/02: exact duplicate winners do not depend on arrival or date."""
    from datetime import UTC, datetime, timedelta

    high = source.model_copy(update={"id": "high", "name": "High", "priority": 1})
    low = source.model_copy(update={"id": "low", "name": "Low", "priority": 2})
    foreign = source.model_copy(update={"id": "foreign", "language": "en", "priority": 3})
    now = datetime.now(UTC)
    base = parse_feed(rss, source)[0]

    def item(config, suffix, title, date):
        return base.model_copy(update={"id": suffix, "url": f"https://news.example.com/{suffix}",
                                       "title": title, "source_id": config.id, "source_name": config.name,
                                       "language": config.language, "published_at": date.isoformat()})

    db.save_success(low.id, [item(low, "low1", "Mesmo título", now),
                             item(low, "case", "Mesmo Título", now)])
    db.save_success(foreign.id, [item(foreign, "foreign", "News with newer date", now + timedelta(days=1))])
    db.save_success(high.id, [item(high, "high1", "Mesmo título", now - timedelta(days=1))])
    sources = [foreign, low, high]
    result = db.feed(sources, "", None, 0, 24)
    assert [a.id for a in result.items] == ["case", "high1", "foreign"]
    assert result.total == 3
    assert [a.id for a in db.feed(sources, "", None, 1, 1).items] == ["high1"]
    assert db.feed(sources, "Mesmo título", None, 0, 10).total == 2
    assert [a.id for a in db.feed(sources, "", low.id, 0, 10).items] == ["case"]
    fallback = db.feed([low, high.model_copy(update={"enabled": False})], "", None, 0, 10)
    assert {a.id for a in fallback.items} == {"low1", "case"}


def test_existing_article_image_backfill_updates_revision(db, source, rss):
    base = parse_feed(rss, source)[0]
    db.save_success(source.id, [base], '"old"')
    with db.connection() as conn:
        conn.execute("PRAGMA user_version=0")
    db.initialize()
    assert db.conditional_headers(source.id) == {}
    revision = db.revision()
    updated = base.model_copy(update={"image_url": "https://news.example.com/cover.jpg"})
    assert db.save_success(source.id, [updated]) == 0
    assert db.get_article(base.id).image_url == updated.image_url
    assert db.revision() == revision + 1
    db.save_success(source.id, [updated])
    assert db.revision() == revision + 1


def test_ed04_migration_backfills_excerpt_and_preserves_existing(db, source, rss):
    article = parse_feed(rss, source)[0]
    db.save_success(source.id, [article], '"previous"')
    with db.connection() as conn:
        conn.execute("ALTER TABLE articles DROP COLUMN excerpt")
        conn.execute("PRAGMA user_version=1")
    db.initialize()
    assert db.get_article(article.id).excerpt is None
    assert db.conditional_headers(source.id) == {}
    revision = db.revision()
    enriched = article.model_copy(update={"excerpt": "Publisher summary"})
    assert db.save_success(source.id, [enriched]) == 0
    assert db.get_article(article.id).excerpt == enriched.excerpt
    assert db.revision() == revision + 1
    assert db.feed([source], "", None, 0, 24).total == 1
