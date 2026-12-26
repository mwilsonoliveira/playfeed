import pytest

from playfeed.config import Source
from playfeed.db import Database


@pytest.fixture
def source():
    return Source(
        id="example", name="Example Test", language="pt-BR", homepage="https://news.example.com/",
        feed_url="https://news.example.com/feed", article_hosts=["news.example.com"],
    )


@pytest.fixture
def db(tmp_path):
    database = Database(tmp_path / "test.sqlite")
    database.initialize()
    return database


@pytest.fixture
def rss():
    return b"""<?xml version="1.0"?><rss version="2.0"><channel>
    <title>Test feed</title>
    <item><title>Demo &amp; test</title>
    <link>https://news.example.com/test?utm_source=feed&amp;id=42#fragment</link>
    <pubDate>Sat, 26 Dec 2026 12:00:00 GMT</pubDate></item>
    <item><title>Older article</title><link>/old</link>
    <pubDate>Fri, 25 Dec 2026 12:00:00 GMT</pubDate></item>
    <item><title>Unsafe</title><link>javascript:alert(1)</link>
    <pubDate>Fri, 25 Dec 2026 12:00:00 GMT</pubDate></item>
    <item><title>Undated</title><link>/no-date</link></item>
    </channel></rss>"""
