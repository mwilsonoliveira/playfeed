import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, Field, field_validator, model_validator

ROOT = Path(__file__).resolve().parents[1]


class Source(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9-]+$")
    name: str
    language: str
    homepage: str
    feed_url: str | None = None
    priority: int = Field(default=1000, ge=0)
    kind: Literal["feed", "news_sitemap"] = "feed"
    path_prefixes: list[str] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)
    article_hosts: list[str]
    enabled: bool = True
    allow_thumbnails: bool = False
    image_hosts: list[str] = Field(default_factory=list)
    # Reviewed publisher license; no production permission is inferred from RSS availability.
    public_thumbnail_license: Literal["https://creativecommons.org/licenses/by-sa/3.0/"] | None = None
    require_thumbnail_credit: bool = False

    @field_validator("homepage", "feed_url")
    @classmethod
    def https_only(cls, value: str | None) -> str | None:
        if value is None:
            return value
        parsed = urlsplit(value)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("source URLs must use HTTPS")
        return value

    @model_validator(mode="after")
    def enabled_requires_feed(self) -> "Source":
        if self.enabled and not self.feed_url:
            raise ValueError("enabled sources require a verified feed URL")
        if self.kind == "news_sitemap" and not self.path_prefixes:
            raise ValueError("news sitemap requires article section prefixes")
        return self


@dataclass(frozen=True)
class Settings:
    db_path: Path = ROOT / "data" / "playfeed.sqlite"
    sources_path: Path = ROOT / "sources.json"
    interval_seconds: int = 900
    scheduler_enabled: bool = True
    turso_url: str | None = None
    turso_token: str | None = field(default=None, repr=False)
    turso_read_only: bool = False
    thumbnails_enabled: bool = True
    thumbnail_policy: Literal["reviewed", "publisher-feed"] = "reviewed"

    def __post_init__(self):
        if self.thumbnail_policy not in ("reviewed", "publisher-feed"):
            raise ValueError("PLAYFEED_THUMBNAIL_POLICY must be reviewed or publisher-feed")
        if bool(self.turso_url) != bool(self.turso_token):
            raise ValueError("TURSO_DATABASE_URL and TURSO_AUTH_TOKEN must be configured together")
        if self.turso_read_only and (not self.turso_url or self.scheduler_enabled):
            raise ValueError("Remote read-only serving requires Turso and disabled schedulers")

    @classmethod
    def from_env(cls) -> "Settings":
        interval = max(60, int(os.getenv("PLAYFEED_INTERVAL_SECONDS", "900")))
        return cls(
            db_path=Path(os.getenv("PLAYFEED_DB_PATH", str(ROOT / "data" / "playfeed.sqlite"))),
            sources_path=Path(os.getenv("PLAYFEED_SOURCES_PATH", str(ROOT / "sources.json"))),
            interval_seconds=interval,
            scheduler_enabled=os.getenv("PLAYFEED_SCHEDULER_ENABLED", "false" if os.getenv("TURSO_DATABASE_URL") else "true").lower() == "true",
            turso_url=os.getenv("TURSO_DATABASE_URL") or None,
            turso_token=os.getenv("TURSO_AUTH_TOKEN") or None,
            turso_read_only=os.getenv("PLAYFEED_TURSO_READ_ONLY", "false").lower() == "true",
            thumbnails_enabled=os.getenv("PLAYFEED_THUMBNAILS_ENABLED", "true").lower() == "true",
            thumbnail_policy=os.getenv("PLAYFEED_THUMBNAIL_POLICY", "reviewed"),
        )


def read_sources(path: Path) -> list[Source]:
    sources = [Source.model_validate(item) for item in json.loads(path.read_text(encoding="utf-8"))]
    if len({s.id for s in sources}) != len(sources):
        raise ValueError("source IDs must be unique")
    return sorted(sources, key=lambda source: source.priority)
