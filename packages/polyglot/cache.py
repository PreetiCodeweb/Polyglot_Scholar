"""Redis cache with a database fallback for translations, search, and jobs."""

from __future__ import annotations

import json
from typing import Any

from packages.polyglot.config import REDIS_URL

_CLIENT = None
_CLIENT_FAILED = False


def redis_client():
    global _CLIENT, _CLIENT_FAILED
    if _CLIENT is not None:
        return _CLIENT
    if _CLIENT_FAILED:
        return None
    try:
        import redis

        client = redis.Redis.from_url(
            REDIS_URL,
            socket_connect_timeout=0.4,
            socket_timeout=None,
            decode_responses=True,
        )
        client.ping()
        _CLIENT = client
        return client
    except Exception:
        _CLIENT_FAILED = True
        return None


def cache_get(key: str) -> Any | None:
    client = redis_client()
    if client is None:
        return None
    try:
        raw = client.get(key)
    except Exception:
        return None
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


def cache_set(key: str, value: Any, ttl_seconds: int = 60 * 60 * 24 * 14) -> None:
    client = redis_client()
    if client is None:
        return
    try:
        client.setex(key, ttl_seconds, json.dumps(value, ensure_ascii=False))
    except Exception:
        return


def cache_status() -> dict[str, Any]:
    client = redis_client()
    return {"redis": bool(client), "url": REDIS_URL}
