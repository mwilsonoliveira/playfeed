import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from .config import Source
from .models import Article, Feed, SourceStatus

SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
  id TEXT PRIMARY KEY, title TEXT NOT NULL, url TEXT NOT NULL UNIQUE,
  source_id TEXT NOT NULL, source_name TEXT NOT NULL, language TEXT NOT NULL,
  published_at TEXT NOT NULL, image_url TEXT
);
CREATE INDEX IF NOT EXISTS idx_articles_date ON articles(published_at DESC, id DESC);
CREATE INDEX IF NOT EXISTS idx_articles_source_date ON articles(source_id, published_at DESC, id DESC);
CREATE TABLE IF NOT EXISTS source_state (
  source_id TEXT PRIMARY KEY, last_checked_at TEXT, last_success_at TEXT,
  last_error TEXT, etag TEXT, last_modified TEXT
);
CREATE TABLE IF NOT EXISTS metadata (id INTEGER PRIMARY KEY CHECK (id = 1), revision INTEGER NOT NULL);
INSERT OR IGNORE INTO metadata(id, revision) VALUES (1, 0);
"""


def utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class Database:
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def connection(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.create_function("casefold", 1, lambda value: value.casefold(), deterministic=True)
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def initialize(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.executescript(SCHEMA)

    def revision(self) -> int:
        with self.connection() as conn:
            return int(conn.execute("SELECT revision FROM metadata WHERE id=1").fetchone()[0])

    def conditional_headers(self, source_id: str) -> dict[str, str]:
        with self.connection() as conn:
            state = conn.execute(
                "SELECT etag, last_modified FROM source_state WHERE source_id=?", (source_id,)
            ).fetchone()
        if not state:
            return {}
        return {name: state[key] for name, key in (
            ("If-None-Match", "etag"), ("If-Modified-Since", "last_modified")
        ) if state[key]}

    def save_success(
        self, source_id: str, articles: list[Article], etag: str | None = None,
        last_modified: str | None = None, not_modified: bool = False,
    ) -> int:
        now = utc_now()
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            inserted = 0
            for article in articles:
                result = conn.execute(
                    """INSERT OR IGNORE INTO articles
                       (id,title,url,source_id,source_name,language,published_at,image_url)
                       VALUES (:id,:title,:url,:source_id,:source_name,:language,:published_at,:image_url)""",
                    article.model_dump(),
                )
                inserted += result.rowcount
            if inserted:
                conn.execute("UPDATE metadata SET revision=revision+1 WHERE id=1")
            if not_modified:
                conn.execute(
                    """INSERT INTO source_state(source_id,last_checked_at,last_success_at)
                       VALUES (?,?,?) ON CONFLICT(source_id) DO UPDATE SET
                       last_checked_at=excluded.last_checked_at,last_success_at=excluded.last_success_at,
                       last_error=NULL""", (source_id, now, now),
                )
            else:
                conn.execute(
                    """INSERT INTO source_state
                       (source_id,last_checked_at,last_success_at,last_error,etag,last_modified)
                       VALUES (?,?,?,NULL,?,?) ON CONFLICT(source_id) DO UPDATE SET
                       last_checked_at=excluded.last_checked_at,last_success_at=excluded.last_success_at,
                       last_error=NULL,etag=excluded.etag,last_modified=excluded.last_modified""",
                    (source_id, now, now, etag, last_modified),
                )
        return inserted

    def save_failure(self, source_id: str, error: str) -> None:
        with self.connection() as conn:
            conn.execute(
                """INSERT INTO source_state(source_id,last_checked_at,last_error)
                   VALUES (?,?,?) ON CONFLICT(source_id) DO UPDATE SET
                   last_checked_at=excluded.last_checked_at,last_error=excluded.last_error""",
                (source_id, utc_now(), error[:200]),
            )

    def feed(self, sources: list[Source], q: str, source: str | None, offset: int, limit: int) -> Feed:
        # Only enabled, configured sources are displayed; disabling a source hides its history.
        enabled_ids = [s.id for s in sources if s.enabled]
        conditions = ["source_id IN (" + ",".join("?" for _ in enabled_ids) + ")"] if enabled_ids else ["0"]
        params: list[str] = enabled_ids.copy()
        if source:
            conditions.append("source_id=?")
            params.append(source)
        if q.strip():
            value = "%" + q.strip().casefold().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
            conditions.append("(casefold(title) LIKE ? ESCAPE '\\' OR casefold(source_name) LIKE ? ESCAPE '\\')")
            params.extend([value, value])
        where = " AND ".join(conditions)
        with self.connection() as conn:
            conn.execute("BEGIN")  # Consistent revision, count and items.
            total = conn.execute(f"SELECT COUNT(*) FROM articles WHERE {where}", params).fetchone()[0]
            items = conn.execute(
                f"SELECT * FROM articles WHERE {where} ORDER BY published_at DESC, id DESC LIMIT ? OFFSET ?",
                [*params, limit, offset],
            ).fetchall()
            revision = conn.execute("SELECT revision FROM metadata WHERE id=1").fetchone()[0]
            states = {row["source_id"]: row for row in conn.execute("SELECT * FROM source_state")}
        statuses = []
        for configured in sources:
            state = states.get(configured.id)
            statuses.append(SourceStatus(
                id=configured.id, name=configured.name, language=configured.language,
                homepage=configured.homepage, enabled=configured.enabled,
                last_success_at=state["last_success_at"] if state else None,
                last_error=state["last_error"] if state else None,
            ))
        checks = [states[s]["last_checked_at"] for s in enabled_ids if s in states]
        successes = [st.last_success_at for st in statuses if st.enabled and st.last_success_at]
        return Feed(items=[Article.model_validate(dict(row)) for row in items],
                    total=total, offset=offset, limit=limit, revision=revision,
                    last_checked_at=max((v for v in checks if v), default=None),
                    last_success_at=max(successes, default=None), sources=statuses)
