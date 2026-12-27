"""Read-only publisher feed thumbnail cache. No visitor-controlled URLs."""
import asyncio
import hashlib
import io
import logging
import os
import time
from pathlib import Path

import httpx
from PIL import Image, ImageOps, UnidentifiedImageError

from .config import Source
from .db import Database
from .parser import canonical_url

VARIANTS = {"low": (40, 35), "card": (640, 77), "hero": (1280, 82)}
MAX_BYTES = 8 * 1024 * 1024
MAX_PIXELS = 25_000_000
CACHE_TTL = 7 * 86400
CACHE_LIMIT = 256 * 1024 * 1024
FAILURE_TTL = 900
logger = logging.getLogger("playfeed.images")


def make_variants(raw: bytes) -> dict[str, bytes]:
    """Decode safely, strip image metadata and resize without stretching/upscaling."""
    with Image.open(io.BytesIO(raw)) as image:
        if image.format not in {"JPEG", "PNG", "WEBP", "GIF", "AVIF"}:
            raise ValueError("unsupported image format")
        if image.width * image.height > MAX_PIXELS:
            raise ValueError("image too large")
        image = ImageOps.exif_transpose(image).convert("RGB")
        result = {}
        for variant, (size, quality) in VARIANTS.items():
            copy = image.copy()
            copy.thumbnail((size, size), Image.Resampling.LANCZOS)
            output = io.BytesIO()
            copy.save(output, format="WEBP", quality=quality, method=3)
            result[variant] = output.getvalue()
        return result


class ImageCache:
    def __init__(self, db: Database, sources: list[Source], root: Path, client: httpx.AsyncClient):
        self.db = db
        self.sources = {source.id: source for source in sources}
        self.root = root
        self.client = client
        self.locks = [asyncio.Lock() for _ in range(64)]
        self.downloads = asyncio.Semaphore(6)
        self.failures: dict[str, float] = {}
        self.next_cleanup = 0.0
        self.cleanup_lock = asyncio.Lock()

    def resolve(self, article_id: str) -> str | None:
        article = self.db.get_article(article_id)
        if not article or not article.image_url:
            return None
        source = self.sources.get(article.source_id)
        if not source or not source.enabled or not source.allow_thumbnails:
            return None
        if source.require_thumbnail_credit and (not article.author or not source.public_thumbnail_license):
            return None
        return canonical_url(article.image_url, source.image_hosts, source.homepage)

    def path(self, key: str, variant: str) -> Path:
        return self.root / f"{key}-{variant}.webp"

    def read(self, key: str, variant: str, *, expired: bool = False) -> bytes | None:
        path = self.path(key, variant)
        try:
            if not expired and time.time() - path.stat().st_mtime > CACHE_TTL:
                return None
            return path.read_bytes()
        except OSError:
            return None

    def write(self, key: str, variants: dict[str, bytes]) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        for variant, data in variants.items():
            path = self.path(key, variant)
            temp = path.with_suffix(".tmp")
            temp.write_bytes(data)
            os.replace(temp, path)

    def cleanup(self) -> None:
        files = []
        now = time.time()
        for path in self.root.glob("*.webp"):
            try:
                stat = path.stat()
                if now - stat.st_mtime > CACHE_TTL:
                    path.unlink(missing_ok=True)
                else:
                    files.append((stat.st_mtime, stat.st_size, path))
            except OSError:
                continue
        size = sum(item[1] for item in files)
        for _, count, path in sorted(files):
            if size <= CACHE_LIMIT:
                break
            try:
                path.unlink(missing_ok=True)
                size -= count
            except OSError:
                continue

    async def maybe_cleanup(self) -> None:
        if time.monotonic() < self.next_cleanup:
            return
        async with self.cleanup_lock:
            if time.monotonic() < self.next_cleanup:
                return
            self.next_cleanup = time.monotonic() + 3600
            self.failures = {key: until for key, until in self.failures.items() if until > time.monotonic()}
            await asyncio.to_thread(self.cleanup)

    async def download(self, url: str) -> bytes:
        async with self.downloads, asyncio.timeout(12):
            async with self.client.stream("GET", url, headers={"Accept": "image/*"}, follow_redirects=False) as response:
                response.raise_for_status()
                if not response.headers.get("content-type", "").lower().startswith("image/"):
                    raise ValueError("not an image response")
                raw = bytearray()
                async for chunk in response.aiter_bytes():
                    raw.extend(chunk)
                    if len(raw) > MAX_BYTES:
                        raise ValueError("image exceeds byte limit")
                return bytes(raw)

    async def get(self, article_id: str, variant: str) -> bytes | None:
        if variant not in VARIANTS:
            return None
        url = await asyncio.to_thread(self.resolve, article_id)
        if not url:
            return None
        key = hashlib.sha256(url.encode()).hexdigest()
        try:
            await self.maybe_cleanup()
            cached = await asyncio.to_thread(self.read, key, variant)
            if cached:
                return cached
            async with self.locks[int(key[:2], 16) % len(self.locks)]:
                # A concurrent low/card/hero request shares the same downloaded image.
                cached = await asyncio.to_thread(self.read, key, variant)
                if cached:
                    return cached
                if self.failures.get(key, 0) > time.monotonic():
                    return None
                try:
                    raw = await self.download(url)
                    variants = await asyncio.to_thread(make_variants, raw)
                    await asyncio.to_thread(self.write, key, variants)
                    return variants[variant]
                except (httpx.HTTPError, TimeoutError, ValueError, OSError, UnidentifiedImageError, Image.DecompressionBombError):
                    self.failures[key] = time.monotonic() + FAILURE_TTL
                    logger.info("image unavailable: article=%s", article_id)
                    return await asyncio.to_thread(self.read, key, variant, expired=True)
        except OSError:
            return None
