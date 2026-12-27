"""Independent, bounded public giveaway snapshot; no visitor-driven upstream fetching."""
import asyncio
import json
import logging
import re
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit

import httpx
from pydantic import BaseModel

from . import USER_AGENT
from .db import Database

URL = "https://www.gamerpower.com/api/giveaways?type=game&sort-by=date"
MAX_BYTES = 2 * 1024 * 1024
MAX_AGE = timedelta(hours=24)
logger = logging.getLogger("playfeed.giveaways")


class Giveaway(BaseModel):
    id: int
    title: str
    platforms: list[str]
    published_at: str
    ends_at: str | None = None
    url: str


class GiveawayFeed(BaseModel):
    items: list[Giveaway]
    last_success_at: str | None = None
    last_error: str | None = None
    stale: bool = False


def parse_date(raw: object) -> datetime | None:
    if not isinstance(raw, str):
        return None
    try:
        value = datetime.fromisoformat(raw)
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
    except (ValueError, OverflowError):
        return None


def safe_listing(raw: object) -> str | None:
    if not isinstance(raw, str) or len(raw) > 600 or any(c in raw for c in "\r\n\\"):
        return None
    try:
        url = urlsplit(raw)
        if (url.scheme == "https" and url.hostname in ("www.gamerpower.com", "gamerpower.com")
                and url.username is None and url.password is None and url.port in (None, 443)
                and re.fullmatch(r"/[a-z0-9-]+/?", url.path) and not url.query and not url.fragment):
            return raw
    except ValueError:
        pass
    return None


def platform_names(raw: object, title: str) -> list[str]:
    if not isinstance(raw, str):
        return []
    allowed = {"steam": "Steam", "epic games store": "Epic Games", "gog": "GOG",
               "itch.io": "itch.io", "android": "Android", "ios": "iOS", "xbox": "Xbox",
               "playstation": "PlayStation", "nintendo switch": "Nintendo Switch"}
    tags = [part.strip().casefold() for part in raw.split(",")]
    stores = [allowed[tag] for tag in tags if tag in allowed]
    if "indiegala" in title.casefold():
        stores.append("IndieGala")
    if "(stove)" in title.casefold():
        stores.append("STOVE")
    if not stores:
        stores = ["PC"] if "pc" in tags else ["Outras"]
    return list(dict.fromkeys(stores))


def normalize(payload: object, now: datetime) -> list[Giveaway]:
    if not isinstance(payload, list):
        # GamerPower documents an object with status 0 when no matching offers exist.
        if isinstance(payload, dict) and payload.get("status") == 0 and "no active" in str(payload.get("status_message", "")).lower():
            return []
        raise ValueError("unexpected giveaway payload")
    if payload and not any(isinstance(item, dict) and type(item.get("id")) is int
                           and isinstance(item.get("type"), str) and isinstance(item.get("status"), str)
                           for item in payload[:1000]):
        raise ValueError("giveaway items missing required fields")
    result: dict[int, Giveaway] = {}
    for raw in payload[:1000]:
        if not isinstance(raw, dict) or raw.get("status") != "Active" or raw.get("type") != "Game":
            continue
        title = raw.get("title")
        if not isinstance(title, str) or not title.strip():
            continue
        if re.search(r"\b(free weekend|free trial|trial|beta|demo|subscription|prime gaming|game pass)\b", title, re.I):
            continue
        worth = raw.get("worth")
        if not isinstance(worth, str) or not re.fullmatch(r"\$[0-9]+(?:\.[0-9]{2})?", worth) or float(worth[1:]) <= 0:
            continue
        published = parse_date(raw.get("published_date"))
        end = parse_date(raw.get("end_date"))
        if not published or published > now or (end is not None and end <= now):
            continue
        if end is None and raw.get("end_date") not in (None, "", "N/A"):
            continue
        url = safe_listing(raw.get("gamerpower_url"))
        ident = raw.get("id")
        if not url or type(ident) is not int or ident <= 0:
            continue
        platforms = platform_names(raw.get("platforms"), title)
        if not platforms:
            continue
        title = re.sub(r"\s*(?:Key )?Giveaway\s*$", "", title, flags=re.I).strip()
        title = re.sub(r"\s*\((?:Steam|Epic Games|GOG|Itch\.?io|IndieGala|STOVE)\)$", "", title, flags=re.I).strip()
        if not title:
            continue
        offer = Giveaway(id=ident, title=" ".join(title.split())[:150], platforms=platforms, url=url,
                         published_at=published.isoformat(timespec="seconds"),
                         ends_at=end.isoformat(timespec="seconds") if end else None)
        if ident not in result or offer.published_at > result[ident].published_at:
            result[ident] = offer
    return sorted(result.values(), key=lambda item: (item.published_at, item.id), reverse=True)[:250]


class GiveawayStore:
    def __init__(self, db: Database):
        self.db = db

    def save(self, items: list[Giveaway], now: datetime) -> None:
        with self.db.connection() as conn:
            conn.execute(
                """INSERT INTO giveaway_snapshot(id, items, last_success_at, last_error)
                   VALUES(1,?,?,NULL) ON CONFLICT(id) DO UPDATE SET
                   items=excluded.items, last_success_at=excluded.last_success_at,last_error=NULL""",
                (json.dumps([item.model_dump() for item in items]), now.isoformat(timespec="seconds")),
            )

    def fail(self, error: str) -> None:
        with self.db.connection() as conn:
            conn.execute("""INSERT INTO giveaway_snapshot(id,items,last_error) VALUES(1,'[]',?)
                            ON CONFLICT(id) DO UPDATE SET last_error=excluded.last_error""", (error[:200],))

    def read(self, now: datetime | None = None) -> GiveawayFeed:
        now = now or datetime.now(UTC)
        with self.db.connection() as conn:
            row = conn.execute("SELECT * FROM giveaway_snapshot WHERE id=1").fetchone()
        if not row:
            return GiveawayFeed(items=[])
        success = parse_date(row["last_success_at"])
        stale = success is not None and now - success > MAX_AGE
        items = [] if stale else [Giveaway.model_validate(item) for item in json.loads(row["items"])]
        return GiveawayFeed(items=[item for item in items if not item.ends_at or parse_date(item.ends_at) > now],
                            last_success_at=row["last_success_at"], last_error=row["last_error"], stale=stale)


async def refresh(store: GiveawayStore, client: httpx.AsyncClient) -> None:
    try:
        async with asyncio.timeout(15):
            async with client.stream("GET", URL) as response:
                response.raise_for_status()
                data = bytearray()
                async for chunk in response.aiter_bytes():
                    data.extend(chunk)
                    if len(data) > MAX_BYTES:
                        raise ValueError("giveaway response exceeds 2 MiB")
                now = datetime.now(UTC)
                items = normalize(json.loads(data), now)
        await asyncio.to_thread(store.save, items, now)
        logger.info("giveaways refreshed: %d active offers", len(items))
    except Exception as exc:
        await asyncio.to_thread(store.fail, type(exc).__name__)
        logger.warning("giveaway refresh failed: %s", type(exc).__name__)


async def giveaway_scheduler(store: GiveawayStore, interval: int) -> None:
    async with httpx.AsyncClient(timeout=12, follow_redirects=False,
                                 headers={"User-Agent": USER_AGENT, "Accept": "application/json"}) as client:
        while True:
            try:
                await refresh(store, client)
            except Exception:
                logger.exception("giveaway loop failed; will retry")
            await asyncio.sleep(interval)
