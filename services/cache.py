"""
Cache simples baseado em SQLite com TTL configurável.
"""
import json
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Optional
from config import Config
from services.db import standalone_connection


def _hash_key(*parts: Any) -> str:
    raw = "|".join(str(p) for p in parts)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:24]


def make_key(platform: str, *parts: Any) -> str:
    return f"{platform}:{_hash_key(*parts)}"


def get(cache_key: str, ttl_hours: Optional[int] = None) -> Optional[Any]:
    ttl_hours = ttl_hours if ttl_hours is not None else Config.CACHE_TTL_HOURS
    with standalone_connection() as conn:
        row = conn.execute(
            "SELECT payload, fetched_at FROM api_cache WHERE cache_key = ?",
            (cache_key,),
        ).fetchone()
    if not row:
        return None
    fetched = datetime.fromisoformat(row[1])
    if datetime.now(timezone.utc) - fetched > timedelta(hours=ttl_hours):
        return None
    try:
        return json.loads(row[0])
    except json.JSONDecodeError:
        return None


def set(cache_key: str, platform: str, payload: Any) -> None:
    with standalone_connection() as conn:
        conn.execute(
            """INSERT INTO api_cache (cache_key, platform, payload, fetched_at)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(cache_key) DO UPDATE SET
                 payload = excluded.payload,
                 fetched_at = excluded.fetched_at""",
            (
                cache_key,
                platform,
                json.dumps(payload, ensure_ascii=False, default=str),
                datetime.now(timezone.utc).isoformat(),
            ),
        )


def get_or_fetch(
    platform: str,
    parts: tuple,
    fetcher: Callable[[], Any],
    ttl_hours: Optional[int] = None,
    force_refresh: bool = False,
) -> Any:
    key = make_key(platform, *parts)
    if not force_refresh:
        cached = get(key, ttl_hours)
        if cached is not None:
            return cached
    fresh = fetcher()
    set(key, platform, fresh)
    return fresh


def invalidate_all() -> None:
    with standalone_connection() as conn:
        conn.execute("DELETE FROM api_cache")
