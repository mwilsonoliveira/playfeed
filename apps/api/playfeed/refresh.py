"""Operator-only one-shot news and giveaway ingestion: python -m playfeed.refresh."""
import asyncio
import logging

import httpx

from . import USER_AGENT
from .collector import ingest_all
from .config import Settings, read_sources
from .db import Database
from .giveaways import GiveawayStore, refresh


async def collect(db: Database, settings: Settings) -> int:
    """Run independent collectors; failure in one does not suppress the other."""
    # Run the two one-shot collectors serially to avoid concurrent cloud write transactions.
    try:
        count = await ingest_all(db, read_sources(settings.sources_path))
    finally:
        async with httpx.AsyncClient(timeout=12, follow_redirects=False,
                                     headers={"User-Agent": USER_AGENT, "Accept": "application/json"}) as client:
            await refresh(GiveawayStore(db), client)
    return count


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    settings = Settings.from_env()
    if settings.turso_read_only:
        raise ValueError("Collection requires a write-enabled database")
    db = Database.from_settings(settings)
    db.initialize()
    count = asyncio.run(collect(db, settings))
    print(f"Inserted {count} headlines.")


if __name__ == "__main__":
    main()
