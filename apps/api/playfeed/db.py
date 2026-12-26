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
  published_at TEXT NOT NULL, image_url TEXT, excerpt TEXT
);
CREATE INDEX IF NOT EXISTS idx_articles_date ON articles(published_at DESC, id DESC);
CREATE INDEX IF NOT EXISTS idx_articles_title ON articles(title);
CREATE INDEX IF NOT EXISTS idx_articles_source_date ON articles(source_id, published_at DESC, id DESC);
CREATE TABLE IF NOT EXISTS source_state (
  source_id TEXT PRIMARY KEY, last_checked_at TEXT, last_success_at TEXT,
  last_error TEXT, etag TEXT, last_modified TEXT
);
CREATE TABLE IF NOT EXISTS metadata (id INTEGER PRIMARY KEY CHECK (id = 1), revision INTEGER NOT NULL);
INSERT OR IGNORE INTO metadata(id, revision) VALUES (1, 0);
CREATE TABLE IF NOT EXISTS giveaway_snapshot (
  id INTEGER PRIMARY KEY CHECK (id = 1), items TEXT NOT NULL,
  last_success_at TEXT, last_error TEXT
);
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
            # Existing installations keep every article. Force one unconditional RSS refresh
            # so previously stored rows can acquire image metadata and excerpts.
            if conn.execute("PRAGMA user_version").fetchone()[0] < 2:
                conn.execute("BEGIN IMMEDIATE")
                if "excerpt" not in {row["name"] for row in conn.execute("PRAGMA table_info(articles)")}:
                    conn.execute("ALTER TABLE articles ADD COLUMN excerpt TEXT")
                conn.execute("UPDATE source_state SET etag=NULL, last_modified=NULL")
                if conn.execute("SELECT 1 FROM articles LIMIT 1").fetchone():
                    conn.execute("UPDATE metadata SET revision=revision+1 WHERE id=1")
                conn.execute("PRAGMA user_version=2")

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
            changed = 0
            for article in articles:
                result = conn.execute(
                    """INSERT OR IGNORE INTO articles
                       (id,title,url,source_id,source_name,language,published_at,image_url,excerpt)
                       VALUES (:id,:title,:url,:source_id,:source_name,:language,:published_at,:image_url,:excerpt)""",
                    article.model_dump(),
                )
                inserted += result.rowcount
                changed += result.rowcount
                if not result.rowcount and article.image_url:
                    update = conn.execute(
                        "UPDATE articles SET image_url=? WHERE url=? AND image_url IS NOT ?",
                        (article.image_url, article.url, article.image_url),
                    )
                    changed += update.rowcount
                if not result.rowcount and article.excerpt:
                    update = conn.execute(
                        "UPDATE articles SET excerpt=? WHERE url=? AND excerpt IS NOT ?",
                        (article.excerpt, article.url, article.excerpt),
                    )
                    changed += update.rowcount
            if changed:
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

    def get_article(self, article_id: str) -> Article | None:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM articles WHERE id=?", (article_id,)).fetchone()
        return Article.model_validate(dict(row)) if row else None

    def feed(self, sources: list[Source], q: str, source: str | None, offset: int, limit: int) -> Feed:
        # Rank exact titles globally before search, source filtering and pagination.
        # Keep alternate publisher rows in storage for fallback when a source is disabled.
        enabled = sorted((s for s in sources if s.enabled), key=lambda s: s.priority)
        enabled_ids = [s.id for s in enabled]
        if enabled:
            values = ",".join("(?,?,?)" for _ in enabled)
            ranking = f"VALUES {values}"
            rank_params = [value for s in enabled for value in (s.id, s.priority, int(s.language == "pt-BR"))]
        else:
            ranking = "SELECT NULL, NULL, NULL WHERE 0"
            rank_params = []
        cte = f"""
        WITH source_rank(source_id,priority,is_br) AS ({ranking}),
        ranked AS (
          SELECT a.*, r.is_br, ROW_NUMBER() OVER (
            PARTITION BY a.title COLLATE BINARY
            ORDER BY r.priority ASC, a.published_at DESC, a.id DESC
          ) AS title_rank
          FROM articles a JOIN source_rank r ON r.source_id=a.source_id
        )"""
        conditions = ["title_rank=1"]
        params = rank_params.copy()
        if source:
            conditions.append("source_id=?")
            params.append(source)
        if q.strip():
            value = "%" + q.strip().casefold().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
            conditions.append("(casefold(title) LIKE ? ESCAPE '\\' OR casefold(source_name) LIKE ? ESCAPE '\\')")
            params.extend([value, value])
        where = " AND ".join(conditions)
        with self.connection() as conn:
            conn.execute("BEGIN")
            total = conn.execute(f"{cte} SELECT COUNT(*) FROM ranked WHERE {where}", params).fetchone()[0]
            items = conn.execute(
                f"{cte} SELECT * FROM ranked WHERE {where} ORDER BY is_br DESC, published_at DESC, id DESC LIMIT ? OFFSET ?",
                [*params, limit, offset],
            ).fetchall()
            revision = conn.execute("SELECT revision FROM metadata WHERE id=1").fetchone()[0]
            states = {row["source_id"]: row for row in conn.execute("SELECT * FROM source_state")}
        statuses = []
        for configured in sorted(sources, key=lambda s: s.priority):
            state = states.get(configured.id)
            statuses.append(SourceStatus(
                id=configured.id, name=configured.name, language=configured.language,
                homepage=configured.homepage, enabled=configured.enabled,
                last_success_at=state["last_success_at"] if state else None,
                last_error=state["last_error"] if state else None,
            ))
        checks = [states[s]["last_checked_at"] for s in enabled_ids if s in states]
        successes = [st.last_success_at for st in statuses if st.enabled and st.last_success_at]
        thumbnail_sources = {s.id for s in enabled if s.allow_thumbnails}
        articles = [Article.model_validate(dict(row)) for row in items]
        for article in articles:
            if article.source_id not in thumbnail_sources:
                article.image_url = None
        return Feed(items=articles, total=total, offset=offset, limit=limit, revision=revision,
                    last_checked_at=max((v for v in checks if v), default=None),
                    last_success_at=max(successes, default=None), sources=statuses)
