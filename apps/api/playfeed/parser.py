import hashlib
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
        if dt.tzinfo is None:  # Ambiguous dates are not trusted.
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


def article_link(node) -> str:
    for child in node:
        if local_name(child.tag) == "link":
            if child.get("href") and child.get("rel", "alternate") == "alternate":
                return child.get("href")
            if child.text and child.text.strip():
                return child.text.strip()
    return ""


def image_link(node, source: Source) -> str | None:
    if not source.allow_thumbnails:
        return None
    for child in node.iter():
        if child.tag in (MEDIA + "thumbnail", MEDIA + "content"):
            url = child.get("url", "")
        elif local_name(child.tag) == "enclosure" and child.get("type", "").startswith("image/"):
            url = child.get("url", "")
        else:
            continue
        validated = canonical_url(url, source.image_hosts, source.homepage)
        if validated:
            return validated
    return None


def parse_feed(raw: bytes, source: Source) -> list[Article]:
    root = ElementTree.fromstring(raw)
    root_name = local_name(root.tag).lower()
    if root_name in ("rss", "rdf"):
        entries = [item for item in root.iter() if local_name(item.tag) == "item"]
    elif root_name == "feed":
        entries = [entry for entry in root if local_name(entry.tag) == "entry"]
    else:
        raise ValueError("not an RSS/Atom feed")
    articles: list[Article] = []
    for node in entries[:MAX_ITEMS]:
        title = clean_title(child_text(node, ("title",)))
        url = canonical_url(article_link(node), source.article_hosts, source.homepage)
        date = publication_date(child_text(node, ("pubDate", "published", "date", "updated")))
        if not title or not url or not date:
            continue
        articles.append(Article(
            id=hashlib.sha256(url.encode()).hexdigest(),
            title=title,
            url=url,
            source_id=source.id,
            source_name=source.name,
            language=source.language,
            published_at=date,
            image_url=image_link(node, source),
        ))
    return articles
