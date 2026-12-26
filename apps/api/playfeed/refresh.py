"""Operator-only manual ingestion: python -m playfeed.refresh."""
import asyncio
import logging

from .collector import ingest_all
from .config import Settings, read_sources
from .db import Database


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    settings = Settings.from_env()
    db = Database(settings.db_path)
    db.initialize()
    count = asyncio.run(ingest_all(db, read_sources(settings.sources_path)))
    print(f"Inserted {count} headlines.")


if __name__ == "__main__":
    main()
