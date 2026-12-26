import json
import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import BaseModel, Field, field_validator

ROOT = Path(__file__).resolve().parents[1]


class Source(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9-]+$")
    name: str
    language: str
    homepage: str
    feed_url: str
    article_hosts: list[str]
    enabled: bool = True
    allow_thumbnails: bool = False
    image_hosts: list[str] = Field(default_factory=list)

    @field_validator("homepage", "feed_url")
    @classmethod
    def https_only(cls, value: str) -> str:
        parsed = urlsplit(value)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("source URLs must use HTTPS")
        return value


@dataclass(frozen=True)
class Settings:
    db_path: Path = ROOT / "data" / "playfeed.sqlite"
    sources_path: Path = ROOT / "sources.json"
    interval_seconds: int = 900
    scheduler_enabled: bool = True

    @classmethod
    def from_env(cls) -> "Settings":
        interval = max(60, int(os.getenv("PLAYFEED_INTERVAL_SECONDS", "900")))
        return cls(
            db_path=Path(os.getenv("PLAYFEED_DB_PATH", str(ROOT / "data" / "playfeed.sqlite"))),
            sources_path=Path(os.getenv("PLAYFEED_SOURCES_PATH", str(ROOT / "sources.json"))),
            interval_seconds=interval,
            scheduler_enabled=os.getenv("PLAYFEED_SCHEDULER_ENABLED", "true").lower() == "true",
        )


def read_sources(path: Path) -> list[Source]:
    sources = [Source.model_validate(item) for item in json.loads(path.read_text(encoding="utf-8"))]
    if len({s.id for s in sources}) != len(sources):
        raise ValueError("source IDs must be unique")
    return sources
