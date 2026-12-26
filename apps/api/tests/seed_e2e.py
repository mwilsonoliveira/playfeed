"""Synthetic data for isolated browser tests; never run on the real database."""
import hashlib
import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from playfeed.config import Source
from playfeed.db import Database
from playfeed.models import Article

SOURCES = [
    Source(id="test-pt", name="Fonte de Teste PT", language="pt-BR", homepage="https://example.com/",
           feed_url="https://example.com/rss", article_hosts=["example.com"]),
    Source(id="test-en", name="Fonte de Teste EN", language="en", homepage="https://example.org/",
           feed_url="https://example.org/rss", article_hosts=["example.org"]),
]


def seed(append: bool) -> None:
    path = Path(__file__).resolve().parents[1] / ".e2e-data"
    path.mkdir(exist_ok=True)
    db_path = path / "test.sqlite"
    if not append:
        for suffix in ("", "-shm", "-wal"):
            Path(str(db_path) + suffix).unlink(missing_ok=True)
    (path / "sources.json").write_text(
        json.dumps([source.model_dump() for source in SOURCES]), encoding="utf-8"
    )
    db = Database(db_path)
    db.initialize()
    now = datetime.now(UTC)
    for i, source in enumerate(SOURCES):
        indices = [99] if append and i == 0 else ([] if append else list(range(i * 14, i * 14 + 14)))
        data = []
        for n in indices:
            title = "NOTÍCIA SINTÉTICA: atualização ao vivo" if append else f"NOTÍCIA SINTÉTICA: manchete de teste {n:02}"
            url = f"{source.homepage}test-{n}"
            date = now + timedelta(minutes=1) if append else now - timedelta(minutes=n)
            data.append(Article(id=hashlib.sha256(url.encode()).hexdigest(), title=title, url=url,
                                source_id=source.id, source_name=source.name, language=source.language,
                                published_at=date.isoformat(timespec="seconds")))
        if data:
            db.save_success(source.id, data)


if __name__ == "__main__":
    seed("--append" in sys.argv)
