import pytest
from defusedxml.common import DefusedXmlException

from playfeed.parser import canonical_url, parse_feed, publication_date


def test_rss_normalization_and_validation(source, rss):
    """ING-02: parse RSS, reject missing/unsafe entries, strip trackers."""
    result = parse_feed(rss, source)
    assert len(result) == 2
    assert result[0].title == "Demo & test"
    assert result[0].url == "https://news.example.com/test?id=42"
    assert result[0].published_at == "2026-12-26T12:00:00+00:00"
    assert result[1].url == "https://news.example.com/old"
    assert result[0].image_url is None


@pytest.mark.parametrize("url", [
    "http://news.example.com/a", "javascript:alert(1)", "https://evil.example/a",
    "https://news.example.com.evil.example/a", "https://evil@news.example.com/a",
    "https://news.example.com:9999/a", "",
])
def test_reject_unsafe_urls(source, url):
    assert canonical_url(url, source.article_hosts, source.homepage) is None


def test_atom_and_permissioned_thumbnail(source):
    raw = b"""<feed xmlns="http://www.w3.org/2005/Atom" xmlns:media="http://search.yahoo.com/mrss/">
      <entry><title type="html">A &lt;b&gt;test&lt;/b&gt;</title>
      <link rel="alternate" href="https://news.example.com/atom"/>
      <published>2026-12-25T12:00:00-03:00</published>
      <media:thumbnail url="https://images.example.com/image.jpg"/>
      </entry></feed>"""
    assert parse_feed(raw, source)[0].image_url is None
    permitted = source.model_copy(update={"allow_thumbnails": True, "image_hosts": ["images.example.com"]})
    item = parse_feed(raw, permitted)[0]
    assert item.title == "A test"
    assert item.image_url == "https://images.example.com/image.jpg"
    assert item.published_at == "2026-12-25T15:00:00+00:00"


def test_xml_entity_rejected(source):
    xml = b'<!DOCTYPE rss [<!ENTITY x "not permitted">]><rss><channel>&x;</channel></rss>'
    with pytest.raises(DefusedXmlException):
        parse_feed(xml, source)


@pytest.mark.parametrize("value", ["", "not a date", "2026-12-26", "2026-12-26T01:00:00"])
def test_no_guessed_publication_dates(value):
    assert publication_date(value) is None


def test_inline_feed_cover_category_and_video_rejection(source):
    """BR-04: only allow-listed feed artwork, relative URLs and game categories."""
    source = source.model_copy(update={"allow_thumbnails": True, "image_hosts": ["news.example.com"],
                                       "categories": ["Games"]})
    body = b'''<rss xmlns:media="http://search.yahoo.com/mrss/"><channel>
      <item><title>Game</title><link>/game</link><pubDate>Sat, 26 Dec 2026 12:00:00 GMT</pubDate>
      <category>Games</category><media:content medium="video" url="https://news.example.com/video"/>
      <media:thumbnail url="https://news.example.com/tiny.jpg"/>
      <description><![CDATA[<img src="https://evil.example/pixel.png"><img src="/cover.jpg">]]></description></item>
      <item><title>Hardware</title><link>/hardware</link><pubDate>Sat, 26 Dec 2026 12:00:00 GMT</pubDate>
      <category>Hardware</category></item></channel></rss>'''
    articles = parse_feed(body, source)
    assert len(articles) == 1
    assert articles[0].image_url == "https://news.example.com/cover.jpg"


def test_rfc_2822_negative_zero_is_utc():
    assert publication_date("Sun, 20 Dec 2026 11:16:21 -0000") == "2026-12-20T11:16:21+00:00"


def test_news_sitemap_only_games_and_image_host(source):
    source = source.model_copy(update={"kind": "news_sitemap", "path_prefixes": ["/games/"],
                                       "allow_thumbnails": True, "image_hosts": ["news.example.com"]})
    raw = b'''<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
      xmlns:news="http://www.google.com/schemas/sitemap-news/0.9"
      xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">
      <url><loc>https://news.example.com/games/one</loc><news:news><news:title>Demo</news:title>
      <news:publication_date>2026-12-26T12:00:00-03:00</news:publication_date></news:news>
      <image:image><image:loc>https://news.example.com/cover.webp</image:loc></image:image></url>
      <url><loc>https://news.example.com/films/two</loc><news:news><news:title>Movie</news:title>
      <news:publication_date>2026-12-26T12:00:00-03:00</news:publication_date></news:news></url>
      </urlset>'''
    result = parse_feed(raw, source)
    assert len(result) == 1
    assert result[0].title == "Demo"
    assert result[0].image_url == "https://news.example.com/cover.webp"


def test_ed04_excerpt_only_from_summary_and_sanitized(source, rss):
    long = ("word " * 50).encode()
    raw = rss.replace(b'<title>Demo &amp; test</title>',
                      b'<title>Demo &amp; test</title><description><![CDATA[<p>First &amp; second</p>'
                      b'<script>hidden()</script><style>.secret{}</style> ' + long + b']]></description>')
    items = parse_feed(raw, source)
    excerpt = items[0].excerpt
    assert excerpt.startswith("First & second")
    assert "hidden" not in excerpt and "secret" not in excerpt
    assert len(excerpt) <= 180 and len(excerpt.split()) <= 25
    assert excerpt.endswith("…") and items[1].excerpt is None
    raw = rss.replace(b'<title>Demo &amp; test</title>', b'<title>Demo &amp; test</title><content>Full body</content>')
    assert parse_feed(raw, source)[0].excerpt is None


def test_ed04_atom_summary_with_nested_markup(source):
    raw = b'''<feed xmlns="http://www.w3.org/2005/Atom"><entry>
      <title>Excerpt</title><link href="https://news.example.com/a"/>
      <published>2026-12-26T12:00:00Z</published>
      <summary type="xhtml"><div xmlns="http://www.w3.org/1999/xhtml"><b>Visible</b><script>hidden</script> words.</div></summary>
      </entry></feed>'''
    assert parse_feed(raw, source)[0].excerpt == "Visible words."
