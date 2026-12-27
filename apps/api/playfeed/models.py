from pydantic import BaseModel


class Article(BaseModel):
    id: str
    title: str
    url: str
    source_id: str
    source_name: str
    language: str
    published_at: str
    image_url: str | None = None
    excerpt: str | None = None
    author: str | None = None
    image_credit: str | None = None
    thumbnail_license: str | None = None


class SourceStatus(BaseModel):
    id: str
    name: str
    language: str
    homepage: str
    enabled: bool
    last_success_at: str | None = None
    last_error: str | None = None


class Feed(BaseModel):
    items: list[Article]
    total: int
    offset: int
    limit: int
    revision: int
    last_checked_at: str | None
    last_success_at: str | None
    sources: list[SourceStatus]
