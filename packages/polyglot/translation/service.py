"""Translation service: detect, one text, batch, and full-paper English copies."""

from __future__ import annotations

import hashlib
import os
import re
from typing import Iterable

import requests

from packages.polyglot.cache import cache_get, cache_set
from packages.polyglot.config import LIBRETRANSLATE_URL, OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL
from packages.polyglot.http import request_json
from packages.polyglot.translation.detect import detect_language

try:
    import certifi

    os.environ.setdefault("SSL_CERT_FILE", certifi.where())
    os.environ.setdefault("REQUESTS_CA_BUNDLE", certifi.where())
except Exception:
    pass
os.environ.setdefault("ARGOS_CHUNK_TYPE", "MINISBD")

PROTECT_PATTERNS = (
    re.compile(r"https?://\S+"),
    re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Z0-9]+\b", re.I),
    re.compile(r"\barXiv:\s*\d{4}\.\d{4,5}(v\d+)?\b", re.I),
    re.compile(r"\[[0-9,\s\-]+\]"),
    re.compile(r"\$\$[^$]+\$\$"),
    re.compile(r"\$[^$]+\$"),
    re.compile(r"\\\([^)]+\\\)"),
    re.compile(r"\\\[[^\]]+\\\]"),
    re.compile(r"\b\d+(?:[.,]\d+)?%?\b"),
    re.compile(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+\b"),
)

CHUNK_SIZE = 420
FAILED_ENGINES = {"passthrough", "failed"}


def _protect(text: str) -> tuple[str, list[str]]:
    held: list[str] = []

    def stash(match: re.Match[str]) -> str:
        held.append(match.group(0))
        return f"XXHOLD{len(held) - 1}XX"

    protected = text
    for pattern in PROTECT_PATTERNS:
        protected = pattern.sub(stash, protected)
    return protected, held


def _restore(text: str, held: Iterable[str]) -> str:
    restored = text
    held_list = list(held)
    for idx in range(len(held_list) - 1, -1, -1):
        value = held_list[idx]
        restored = restored.replace(f"XXHOLD{idx}XX", value)
        restored = restored.replace(f"XXHOLD{idx}", value)
        restored = restored.replace(f"⟦CITE{idx}⟧", value)
        restored = restored.replace(f"[CITE{idx}]", value)
        restored = restored.replace(f"(CITE{idx})", value)
        restored = restored.replace(f"CITE{idx}⟧", value)
    return restored


def _cache_key(text: str, source: str, target: str) -> str:
    digest = hashlib.sha256(f"{source}|{target}|{text}".encode("utf-8")).hexdigest()
    return digest


def _db_cache_get(key: str) -> dict | None:
    try:
        from packages.polyglot.db import SessionLocal
        from packages.polyglot.models import TranslationCache

        session = SessionLocal()
        try:
            row = session.query(TranslationCache).filter(TranslationCache.cache_key == key).one_or_none()
            if row is None:
                return None
            return {
                "text": row.translated_text,
                "engine": row.engine,
                "source": row.source_lang,
                "target": row.target_lang,
                "status": "ok",
                "cached": True,
            }
        finally:
            session.close()
    except Exception:
        return None


def _db_cache_set(key: str, text: str, source: str, target: str, translated: str, engine: str) -> None:
    try:
        from packages.polyglot.db import SessionLocal
        from packages.polyglot.models import TranslationCache

        session = SessionLocal()
        try:
            existing = session.query(TranslationCache).filter(TranslationCache.cache_key == key).one_or_none()
            if existing is None:
                session.add(
                    TranslationCache(
                        cache_key=key,
                        source_lang=source,
                        target_lang=target,
                        source_text=text[:8000],
                        translated_text=translated,
                        engine=engine,
                    )
                )
                session.commit()
        finally:
            session.close()
    except Exception:
        return


PUBLIC_LIBRETRANSLATE_URLS = (
    "https://translate.adminforge.de",
    "https://translate.envs.net",
)


def _lt_code(code: str) -> str:
    value = (code or "en").strip()
    lowered = value.lower()
    if lowered in {"zh", "zh-cn", "zh-hans"}:
        return "zh-Hans"
    if lowered in {"zh-tw", "zh-hant"}:
        return "zh-Hant"
    return lowered.split("-")[0]


def _libretranslate_urls() -> list[str]:
    urls: list[str] = []
    if LIBRETRANSLATE_URL:
        urls.append(LIBRETRANSLATE_URL.rstrip("/"))
    public = os.environ.get("POLYGLOT_PUBLIC_TRANSLATE", "0") == "1"
    if not public:
        try:
            import argostranslate.translate  # noqa: F401
        except Exception:
            public = True
    if public:
        for url in PUBLIC_LIBRETRANSLATE_URLS:
            if url not in urls:
                urls.append(url)
    return urls


def _libretranslate(text: str, source: str, target: str) -> str | None:
    payload = {
        "q": text,
        "source": _lt_code(source),
        "target": _lt_code(target),
        "format": "text",
    }
    for base in _libretranslate_urls():
        try:
            data = request_json(
                "POST",
                base.rstrip("/") + "/translate",
                source="libretranslate",
                json_body=payload,
                timeout=20,
            )
            if isinstance(data, dict) and data.get("translatedText"):
                return str(data["translatedText"])
        except Exception:
            continue
    return None


def _openai_translate(text: str, source: str, target: str) -> str | None:
    if not OPENAI_API_KEY:
        return None
    try:
        data = request_json(
            "POST",
            OPENAI_BASE_URL.rstrip("/") + "/chat/completions",
            source="openai",
            headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
            json_body={
                "model": OPENAI_MODEL,
                "temperature": 0,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "Translate the user text. Keep placeholders like XXHOLD0XX unchanged. "
                            "Keep numbers, names, equations, and citation markers unchanged. "
                            "Do not add commentary."
                        ),
                    },
                    {
                        "role": "user",
                        "content": f"Source language: {source}\nTarget language: {target}\n\n{text}",
                    },
                ],
            },
        )
        return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return None


def _local_model(text: str, source: str, target: str) -> str | None:
    try:
        import argostranslate.translate
    except Exception:
        return None
    try:
        translated = argostranslate.translate.translate(text, source, target)
        return translated or None
    except Exception:
        return None


def _mymemory(text: str, source: str, target: str) -> str | None:
    if not text.strip():
        return text
    try:
        response = requests.get(
            "https://api.mymemory.translated.net/get",
            params={"q": text[:450], "langpair": f"{source}|{target}"},
            timeout=20,
        )
        if response.status_code != 200:
            return None
        translated = response.json().get("responseData", {}).get("translatedText")
        if translated and "MYMEMORY WARNING" not in translated.upper():
            return translated
    except Exception:
        return None
    return None


def _split_chunks(text: str, size: int = CHUNK_SIZE) -> list[str]:
    if len(text) <= size:
        return [text]
    chunks: list[str] = []
    remaining = text
    while remaining:
        if len(remaining) <= size:
            chunks.append(remaining)
            break
        cut = remaining.rfind(" ", 0, size)
        if cut < size // 3:
            cut = size
        chunks.append(remaining[:cut])
        remaining = remaining[cut:].lstrip()
    return [chunk for chunk in chunks if chunk]


def _changed_translation(original: str, translated: str, source: str, target: str) -> bool:
    if not (translated or "").strip():
        return False
    if source == target:
        return True
    return translated.strip() != (original or "").strip()


def _translate_chunk(text: str, source: str, target: str) -> tuple[str, str]:
    protected, held = _protect(text)
    for engine, fn in (
        ("libretranslate", _libretranslate),
        ("openai", _openai_translate),
        ("argos", _local_model),
        ("mymemory", _mymemory),
    ):
        translated = fn(protected, source, target)
        if not translated:
            continue
        restored = _restore(translated, held)
        if _changed_translation(text, restored, source, target):
            return restored, engine
    return text, "passthrough"


def translate_text(text: str, source: str, target: str) -> dict[str, str]:
    source = (source or "en").split("-")[0]
    target = (target or "en").split("-")[0]
    if not text:
        return {
            "text": text,
            "engine": "identity",
            "source": source,
            "target": target,
            "status": "ok",
        }
    if source == target:
        return {
            "text": text,
            "engine": "identity",
            "source": source,
            "target": target,
            "status": "ok",
        }

    key = _cache_key(text, source, target)
    cached = cache_get(f"tr:{key}")
    if isinstance(cached, dict) and _changed_translation(text, str(cached.get("text") or ""), source, target):
        cached["cached"] = True
        return cached
    db_cached = _db_cache_get(key)
    if db_cached and _changed_translation(text, str(db_cached.get("text") or ""), source, target):
        cache_set(f"tr:{key}", db_cached)
        return db_cached

    paragraphs = text.split("\n")
    translated_paragraphs: list[str] = []
    engines: list[str] = []
    failed = 0
    total = 0
    for paragraph in paragraphs:
        if not paragraph.strip():
            translated_paragraphs.append(paragraph)
            continue
        pieces = _split_chunks(paragraph)
        piece_out: list[str] = []
        for piece in pieces:
            translated, engine = _translate_chunk(piece, source, target)
            piece_out.append(translated)
            engines.append(engine)
            total += 1
            if engine in FAILED_ENGINES:
                failed += 1
        translated_paragraphs.append(" ".join(piece_out))
    engine = next((item for item in engines if item not in FAILED_ENGINES), engines[0] if engines else "passthrough")
    status = "ok"
    if total and failed == total:
        status = "failed"
        engine = "passthrough"
    elif failed:
        status = "partial"
    result = {
        "text": "\n".join(translated_paragraphs),
        "engine": engine,
        "source": source,
        "target": target,
        "status": status,
    }
    if status != "failed":
        cache_set(f"tr:{key}", result)
        _db_cache_set(key, text, source, target, result["text"], engine)
    return result


def translate_preserving_citations(text: str, source: str, target: str) -> dict[str, str]:
    return translate_text(text, source, target)


def translate_batch(texts: list[str], source: str, target: str) -> list[dict[str, str]]:
    return [translate_text(text, source, target) for text in texts]


def _split_sections(markdown: str) -> list[str]:
    parts = re.split(r"(?m)(?=^#{1,6}\s)", markdown)
    sections = [part.strip() for part in parts if part.strip()]
    return sections or ([markdown] if markdown.strip() else [])


def translate_paper(markdown: str, language: str | None = None) -> dict:
    detected = detect_language(markdown[:5000] if markdown else "")
    source = (language or str(detected["language"]) or "en").split("-")[0]
    if not markdown.strip():
        return {
            "text": markdown,
            "engine": "identity",
            "source": source,
            "target": "en",
            "status": "failed",
            "language": source,
        }
    if source == "en":
        return {
            "text": markdown,
            "engine": "identity",
            "source": "en",
            "target": "en",
            "status": "skipped",
            "language": "en",
        }

    sections = _split_sections(markdown)
    translated_sections: list[str] = []
    engines: list[str] = []
    failed = 0
    for section in sections:
        result = translate_text(section, source, "en")
        translated_sections.append(result["text"])
        engines.append(result["engine"])
        if result.get("status") == "failed" or result["engine"] in FAILED_ENGINES:
            failed += 1
        elif result.get("status") == "partial":
            failed += 1
    status = "complete"
    if failed == len(sections):
        status = "failed"
    elif failed:
        status = "partial"
    engine = next((item for item in engines if item not in FAILED_ENGINES | {"identity"}), "passthrough")
    return {
        "text": "\n\n".join(translated_sections),
        "engine": engine,
        "source": source,
        "target": "en",
        "status": status,
        "language": source,
        "section_count": len(sections),
        "failed_sections": failed,
    }
