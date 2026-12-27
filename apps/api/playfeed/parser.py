import hashlib
import re
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

from defusedxml import ElementTree

from .config import Source
from .models import Article

MAX_ITEMS = 250
TRACKING = {"fbclid", "gclid", "mc_cid", "mc_eid", "ref_src"}
MEDIA = "{http://search.yahoo.com/mrss/}"


class TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def clean_title(value: str) -> str:
    parser = TextExtractor()
    parser.feed(value)
    parser.close()
    return " ".join(" ".join(parser.parts).split())[:400]


class ExcerptExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.hidden: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self.hidden.append(tag)

    def handle_endtag(self, tag):
        if self.hidden and self.hidden[-1] == tag:
            self.hidden.pop()

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def article_excerpt(node) -> str | None:
    # Only explicit publisher summaries, never full content:encoded or article bodies.
    for child in node:
        if local_name(child.tag) not in ("description", "summary"):
            continue
        parser = ExcerptExtractor()
        if len(child):
            def visible(element):
                parts = [element.text or ""]
                for nested in element:
                    if local_name(nested.tag) not in ("script", "style", "noscript"):
                        parts.extend(visible(nested))
                    parts.append(nested.tail or "")
                return parts
            parser.feed(" ".join(visible(child)))
        else:
            parser.feed(child.text or "")
        parser.close()
        words = " ".join(parser.parts).split()
        result = " ".join(words[:25])
        if len(result) > 180 or len(words) > 25:
            result = result[:179].rsplit(" ", 1)[0] if len(result) > 179 and " " in result[:179] else result[:179]
            result += "…"
        if result:
            return result
    return None


def canonical_url(value: str, hosts: list[str], base: str) -> str | None:
    try:
        parsed = urlsplit(urljoin(base, value.strip()))
        hostname = parsed.hostname
        if (
            parsed.scheme != "https"
            or hostname not in {host.lower() for host in hosts}
            or parsed.username is not None
            or parsed.password is not None
            or parsed.port not in (None, 443)
        ):
            return None
        if not value.strip() or any(c in value for c in ("\r", "\n", "\\")):
            return None
        query = [(k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True)
                 if not k.lower().startswith("utm_") and k.lower() not in TRACKING]
        # Keep the original nontracking argument order to avoid changing semantics.
        return urlunsplit(("https", hostname, parsed.path or "/", urlencode(query), ""))
    except (ValueError, TypeError):
        return None


def publication_date(value: str) -> str | None:
    if not value:
        return None
    try:
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            dt = parsedate_to_datetime(value)
        if dt.tzinfo is None:
            # RFC 2822 -0000 is explicitly UTC (original local offset unknown).
            # G1 uses this valid RSS date form; truly absent offsets remain rejected.
            if value.strip().endswith("-0000"):
                dt = dt.replace(tzinfo=UTC)
            else:
                return None
        return dt.astimezone(UTC).isoformat(timespec="seconds")
    except (TypeError, ValueError, OverflowError):
        return None


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def child_text(node, names: tuple[str, ...]) -> str:
    for name in names:
        for child in node:
            if local_name(child.tag) == name:
                text = "".join(child.itertext()).strip()
                if text:
                    return text
    return ""



def clean_credit(value: str) -> str | None:
    name = clean_title(value)
    # Blogger RSS commonly represents authors as noreply@blogger.com (Name).
    match = re.fullmatch(r"[^\s()]+@[^\s()]+\s*\(([^()]+)\)", name)
    if match:
        name = match.group(1).strip()
    if not name or "@" in name or name.lower() in {"unknown", "anonymous", "noreply", "admin"}:
        return None
    return name[:120]


def publisher_credit(node, source: Source) -> str | None:
    """Preserve public contributor names; never expose email addresses."""
    if not source.allow_thumbnails:
        return None
    for child in node:
        if local_name(child.tag) not in ("creator", "author"):
            continue
        name = clean_credit(child_text(child, ("name",)) if len(child) else (child.text or ""))
        if not name:
            continue
        # A distinct media credit disqualifies an image from the reviewed blanket license.
        credits = [clean_title(c.text or "") for c in node.iter() if c.tag == MEDIA + "credit"]
        if source.public_thumbnail_license and any(
            credit and credit.casefold() not in {name.casefold(), source.name.casefold()} for credit in credits
        ):
            return None
        return name
    return None


def media_credit(node, source: Source, image_url: str) -> str | None:
    """Only use explicit credits scoped to the selected media or the entry itself."""
    credit_nodes = [c for c in node if c.tag == MEDIA + "credit"]
    for media in node.iter():
        if media.tag in (MEDIA + "content", MEDIA + "thumbnail") and canonical_url(
            media.get("url", ""), source.image_hosts, source.homepage
        ) == image_url:
            credit_nodes.extend(c for c in media if c.tag == MEDIA + "credit")
    credits = [name for c in credit_nodes if (name := clean_credit(c.text or ""))]
    return " · ".join(dict.fromkeys(credits))[:240] or None


def article_link(node) -> str:
    for child in node:
        if local_name(child.tag) == "link":
            if child.get("href") and child.get("rel", "alternate") == "alternate":
                return child.get("href")
            if child.text and child.text.strip():
                return child.text.strip()
    return ""


class FeedImageExtractor(HTMLParser):
    """Extract only image metadata from the inline feed, never the article page."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.urls: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        data = dict(attrs)
        if tag == "img":
            for key in ("data-src", "data-lazy-src", "src"):
                if data.get(key):
                    self.urls.append(data[key])


def image_link(node, source: Source) -> str | None:
    if not source.allow_thumbnails:
        return None
    candidates: list[str] = []
    thumbnails: list[str] = []
    for child in node.iter():
        if child.tag == MEDIA + "content" and (
            child.get("medium") == "image" or child.get("type", "").startswith("image/")
        ):
            candidates.append(child.get("url", ""))
        elif child.tag == MEDIA + "thumbnail":
            thumbnails.append(child.get("url", ""))
        elif local_name(child.tag) == "enclosure" and child.get("type", "").startswith("image/"):
            candidates.append(child.get("url", ""))
    # Prefer advertised full image / inline feed cover to a tiny Media RSS thumbnail.
    for child in node:
        if local_name(child.tag) in ("description", "encoded", "summary", "content"):
            extractor = FeedImageExtractor()
            extractor.feed(child.text or "")
            extractor.close()
            candidates.extend(extractor.urls)
            for image in child.iter():
                if local_name(image.tag) == "img":
                    candidates.append(image.get("src", ""))
    for url in candidates + thumbnails:
        validated = canonical_url(url, source.image_hosts, source.homepage)
        if validated:
            return validated
    return None


def matches_category(node, source: Source) -> bool:
    if not source.categories:
        return True
    wanted = {value.casefold() for value in source.categories}
    categories = {(child.get("term") or child.text or "").strip().casefold()
                  for child in node if local_name(child.tag) == "category"}
    return bool(categories & wanted)


NEWS_NS = "{http://www.google.com/schemas/sitemap-news/0.9}"
IMAGE_NS = "{http://www.google.com/schemas/sitemap-image/1.1}"
SITEMAP_NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"


def parse_news_sitemap(root, source: Source) -> list[Article]:
    if root.tag != SITEMAP_NS + "urlset":
        raise ValueError("not a news sitemap")
    articles = []
    for node in list(root)[:1000]:
        if node.tag != SITEMAP_NS + "url":
            continue
        url = canonical_url(node.findtext(SITEMAP_NS + "loc", ""), source.article_hosts, source.homepage)
        if not url or not any(urlsplit(url).path.startswith(prefix) for prefix in source.path_prefixes):
            continue
        news = node.find(NEWS_NS + "news")
        if news is None:
            continue
        title = clean_title(news.findtext(NEWS_NS + "title", ""))
        date = publication_date(news.findtext(NEWS_NS + "publication_date", ""))
        if not title or not date:
            continue
        image = None
        if source.allow_thumbnails:
            image = canonical_url(node.findtext(IMAGE_NS + "image/" + IMAGE_NS + "loc", ""),
                                  source.image_hosts, source.homepage)
        articles.append(Article(id=hashlib.sha256(url.encode()).hexdigest(), title=title, url=url,
                                source_id=source.id, source_name=source.name, language=source.language,
                                published_at=date, image_url=image))
    return sorted(articles, key=lambda a: a.published_at, reverse=True)[:MAX_ITEMS]


def parse_feed(raw: bytes, source: Source) -> list[Article]:
    root = ElementTree.fromstring(raw)
    if source.kind == "news_sitemap":
        return parse_news_sitemap(root, source)
    root_name = local_name(root.tag).lower()
    if root_name in ("rss", "rdf"):
        entries = [item for item in root.iter() if local_name(item.tag) == "item"]
    elif root_name == "feed":
        entries = [entry for entry in root if local_name(entry.tag) == "entry"]
    else:
        raise ValueError("not an RSS/Atom feed")
    articles: list[Article] = []
    for node in entries[:MAX_ITEMS]:
        if not matches_category(node, source):
            continue
        title = clean_title(child_text(node, ("title",)))
        url = canonical_url(article_link(node), source.article_hosts, source.homepage)
        date = publication_date(child_text(node, ("pubDate", "published", "date", "updated")))
        if not title or not url or not date:
            continue
        image_url = image_link(node, source)
        articles.append(Article(
            id=hashlib.sha256(url.encode()).hexdigest(),
            title=title,
            url=url,
            source_id=source.id,
            source_name=source.name,
            language=source.language,
            published_at=date,
            image_url=image_url,
            excerpt=article_excerpt(node),
            author=publisher_credit(node, source) if image_url else None,
            image_credit=media_credit(node, source, image_url) if image_url else None,
        ))
    return articles
