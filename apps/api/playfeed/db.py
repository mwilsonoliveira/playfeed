import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from time import monotonic

import httpx

from .config import Settings, Source
from .models import Article, Feed, SourceStatus
from .parser import canonical_url
from .turso import TursoConnection, cloud_url

SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
  id TEXT PRIMARY KEY, title TEXT NOT NULL, url TEXT NOT NULL UNIQUE,
  source_id TEXT NOT NULL, source_name TEXT NOT NULL, language TEXT NOT NULL,
  published_at TEXT NOT NULL, image_url TEXT, excerpt TEXT, author TEXT, image_credit TEXT,
  search_title TEXT NOT NULL DEFAULT '', search_source TEXT NOT NULL DEFAULT ''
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
CREATE TABLE IF NOT EXISTS schema_version (id INTEGER PRIMARY KEY CHECK (id=1), version INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS giveaway_snapshot (
  id INTEGER PRIMARY KEY CHECK (id = 1), items TEXT NOT NULL,
  last_success_at TEXT, last_error TEXT
);
"""


def utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class Database:
    def __init__(self, path: Path, turso_url: str | None = None, turso_token: str | None = None,
                 read_only: bool = False, client: httpx.Client | None = None):
        self.path = path
        if bool(turso_url) != bool(turso_token):
            raise ValueError("Turso requires URL and token")
        self.turso_url = cloud_url(turso_url) if turso_url else None
        self._token = turso_token
        self.read_only = read_only
        self._client = client
        self._lock = Lock()
        self._cached_revision = None
        self._feed_cache = {}

    @classmethod
    def from_settings(cls, settings: Settings):
        return cls(settings.db_path, settings.turso_url, settings.turso_token, settings.turso_read_only)

    @staticmethod
    def _many(conn, statements):
        if isinstance(conn, TursoConnection):
            return conn.execute_many(statements)
        return [conn.execute(sql, args) for sql, args in statements]

    @contextmanager
    def connection(self):
        if self.turso_url:
            with TursoConnection(self.turso_url, self._token or "", self._client) as conn:
                yield conn
            return
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.create_function("casefold", 1, lambda value: value.casefold(), deterministic=True)
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def initialize(self) -> None:
        if self.turso_url:
            with self.connection() as conn:
                if self.read_only:
                    version = conn.execute("SELECT version FROM schema_version WHERE id=1").fetchone()
                    if not version or version[0] not in (3, 4, 5):
                        raise RuntimeError("Initialize the remote database with the collector before serving")
                    conn.execute("SELECT search_title, search_source FROM articles LIMIT 1")
                    return
                # BEGIN IMMEDIATE serializes migrations against another writer.
                conn.execute("BEGIN IMMEDIATE")
                self._many(conn, [(sql.strip(), ()) for sql in SCHEMA.split(";") if sql.strip()])
                version = conn.execute("SELECT version FROM schema_version WHERE id=1").fetchone()
                if not version or version[0] < 5:
                    self._migrate_search(conn)
                    self._migrate_attribution(conn)
                    self._migrate_image_credit(conn)
                    conn.execute("INSERT INTO schema_version VALUES (1,5) ON CONFLICT(id) DO UPDATE SET version=5")
                elif version[0] != 5:
                    raise RuntimeError("Unsupported remote schema version")
            return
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
            self._migrate_search(conn)
            self._migrate_attribution(conn)
            self._migrate_image_credit(conn)
            conn.execute("INSERT INTO schema_version VALUES (1,5) ON CONFLICT(id) DO UPDATE SET version=5")

    def _migrate_search(self, conn):
        cols = {row["name"] for row in conn.execute("PRAGMA table_info(articles)")}
        if "excerpt" not in cols:
            conn.execute("ALTER TABLE articles ADD COLUMN excerpt TEXT")
            conn.execute("UPDATE source_state SET etag=NULL, last_modified=NULL")
        for col in ("search_title", "search_source"):
            if col not in cols:
                conn.execute(f"ALTER TABLE articles ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")
        # Backfill only rows not normalized yet; existing headlines remain intact.
        rows = conn.execute("SELECT id,title,source_name FROM articles WHERE search_title='' OR search_source=''").fetchall()
        self._many(conn, [("UPDATE articles SET search_title=?,search_source=? WHERE id=?",
                           (row["title"].casefold(), row["source_name"].casefold(), row["id"])) for row in rows])

    def _migrate_attribution(self, conn):
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(articles)")}
        if "author" not in columns:
            conn.execute("ALTER TABLE articles ADD COLUMN author TEXT")
            conn.execute("UPDATE source_state SET etag=NULL, last_modified=NULL WHERE source_id='gameblast'")

    def _migrate_image_credit(self, conn):
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(articles)")}
        if "image_credit" not in columns:
            conn.execute("ALTER TABLE articles ADD COLUMN image_credit TEXT")
            # Backfill contributor/explicit media credit and newly enabled publisher images once.
            conn.execute("UPDATE source_state SET etag=NULL, last_modified=NULL")

    def revision(self) -> int:
        with self.connection() as conn:
            return int(conn.execute("SELECT revision FROM metadata WHERE id=1").fetchone()[0])

    def shared_revision(self) -> int:
        if not self.turso_url:
            return self.revision()
        with self._lock:
            now = monotonic()
            if self._cached_revision and now - self._cached_revision[0] < 15:
                return self._cached_revision[1]
            revision = self.revision()
            if self._cached_revision and revision != self._cached_revision[1]:
                self._feed_cache.clear()
            self._cached_revision = (now, revision)
            return revision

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
            inserts = self._many(conn, [
                ("""INSERT OR IGNORE INTO articles
                   (id,title,url,source_id,source_name,language,published_at,image_url,excerpt,author,image_credit,search_title,search_source)
                   VALUES (:id,:title,:url,:source_id,:source_name,:language,:published_at,:image_url,:excerpt,:author,:image_credit,
                           :search_title,:search_source)""",
                 {**article.model_dump(exclude={"thumbnail_license"}), "search_title": article.title.casefold(),
                  "search_source": article.source_name.casefold()}) for article in articles
            ])
            inserted = sum(result.rowcount for result in inserts)
            updates = []
            for article, result in zip(articles, inserts, strict=True):
                if not result.rowcount and article.image_url:
                    updates.append(("UPDATE articles SET image_url=? WHERE url=? AND image_url IS NOT ?",
                                    (article.image_url, article.url, article.image_url)))
                if not result.rowcount and (article.image_url or article.source_id == "gameblast"):
                    # Replace stale attribution when metadata changes; GameBlast missing credit revokes publication.
                    updates.append(("UPDATE articles SET author=?, image_credit=? WHERE url=? AND (author IS NOT ? OR image_credit IS NOT ?)",
                                    (article.author, article.image_credit, article.url, article.author, article.image_credit)))
                if not result.rowcount and article.excerpt:
                    updates.append(("UPDATE articles SET excerpt=? WHERE url=? AND excerpt IS NOT ?",
                                    (article.excerpt, article.url, article.excerpt)))
            changed = inserted + sum(result.rowcount for result in self._many(conn, updates))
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
        if not self.turso_url or not self.read_only or q.strip() or offset:
            return self._query_feed(sources, q, source, offset, limit)
        key = (source, limit, tuple((s.id, s.enabled, s.priority, s.allow_thumbnails, s.require_thumbnail_credit, s.public_thumbnail_license, tuple(s.image_hosts), s.homepage) for s in sources))
        with self._lock:
            now = monotonic()
            cached = self._feed_cache.get(key)
            if cached and now - cached[0] < 30:
                return cached[1].model_copy(deep=True)
            result = self._query_feed(sources, q, source, offset, limit)
            if len(self._feed_cache) >= 24:
                self._feed_cache.clear()
            self._feed_cache[key] = (now, result)
            return result.model_copy(deep=True)

    def _query_feed(self, sources: list[Source], q: str, source: str | None, offset: int, limit: int) -> Feed:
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
            conditions.append("(search_title LIKE ? ESCAPE '\\' OR search_source LIKE ? ESCAPE '\\')")
            params.extend([value, value])
        where = " AND ".join(conditions)
        with self.connection() as conn:
            conn.execute("BEGIN")
            counts, page, revisions, source_states = self._many(conn, [
                (f"{cte} SELECT COUNT(*) FROM ranked WHERE {where}", params),
                (f"{cte} SELECT * FROM ranked WHERE {where} ORDER BY is_br DESC, published_at DESC, id DESC LIMIT ? OFFSET ?",
                 [*params, limit, offset]),
                ("SELECT revision FROM metadata WHERE id=1", ()),
                ("SELECT * FROM source_state", ()),
            ])
            total = counts.fetchone()[0]
            items = page.fetchall()
            revision = revisions.fetchone()[0]
            states = {row["source_id"]: row for row in source_states}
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
        thumbnail_sources = {s.id: s for s in enabled if s.allow_thumbnails}
        articles = [Article.model_validate(dict(row)) for row in items]
        for article in articles:
            source_config = thumbnail_sources.get(article.source_id)
            if not source_config or (source_config.require_thumbnail_credit and
                                     (not article.author or not source_config.public_thumbnail_license)):
                article.image_url = None
            if article.image_url and source_config:
                article.image_url = canonical_url(article.image_url, source_config.image_hosts, source_config.homepage)
                if article.image_url and article.author:
                    article.thumbnail_license = source_config.public_thumbnail_license
        return Feed(items=articles, total=total, offset=offset, limit=limit, revision=revision,
                    last_checked_at=max((v for v in checks if v), default=None),
                    last_success_at=max(successes, default=None), sources=statuses)
