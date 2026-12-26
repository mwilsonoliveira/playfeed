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
