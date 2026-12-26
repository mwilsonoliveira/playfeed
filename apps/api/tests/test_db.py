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
