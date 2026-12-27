"""Query and paper language detection."""

from __future__ import annotations

import re
from collections import Counter

SCRIPT_RANGES = (
    ("zh", r"[\u4e00-\u9fff]"),
    ("ja", r"[\u3040-\u30ff]"),
    ("ko", r"[\uac00-\ud7af]"),
    ("ar", r"[\u0600-\u06ff]"),
    ("hi", r"[\u0900-\u097f]"),
    ("bn", r"[\u0980-\u09ff]"),
    ("ru", r"[\u0400-\u04ff]"),
    ("el", r"[\u0370-\u03ff]"),
    ("he", r"[\u0590-\u05ff]"),
    ("th", r"[\u0e00-\u0e7f]"),
)

SCRIPT_MIN_HITS = 4

LATIN_HINTS = {
    "es": {"el", "la", "los", "las", "una", "investigación", "artículo", "qué", "cómo", "cuál", "para"},
    "hi": {"kya", "kaise", "hai", "hota", "mein", "kyun", "kahan", "nahi", "nahin", "hain", "wala"},
    "fr": {"le", "la", "les", "une", "recherche", "article"},
    "de": {"der", "die", "das", "und", "forschung", "artikel"},
    "pt": {"o", "a", "os", "as", "pesquisa", "artigo"},
    "it": {"il", "la", "gli", "ricerca", "articolo"},
}


def _script_language(sample: str) -> dict[str, str | float] | None:
    counts = Counter()
    for lang, pattern in SCRIPT_RANGES:
        counts[lang] = len(re.findall(pattern, sample))
    if not counts:
        return None
    lang, hits = counts.most_common(1)[0]
    if hits >= SCRIPT_MIN_HITS:
        return {"language": lang, "confidence": min(0.99, hits / max(len(sample), 1) * 4), "method": "script"}
    return None


def _latin_hint_language(sample: str) -> dict[str, str | float] | None:
    tokens = set(re.findall(r"[A-Za-zÀ-ÿ]+", sample.lower()))
    best_lang, best_hits = "en", 0
    for lang, hints in LATIN_HINTS.items():
        hits = len(tokens & hints)
        if hits > best_hits:
            best_lang, best_hits = lang, hits
    if best_hits >= 2:
        return {"language": best_lang, "confidence": 0.55, "method": "hints"}
    return None


def detect_language(text: str) -> dict[str, str | float]:
    sample = (text or "").strip()
    if not sample:
        return {"language": "en", "confidence": 0.0, "method": "empty"}

    scripted = _script_language(sample)
    if scripted:
        return scripted

    hinted = _latin_hint_language(sample)
    if hinted:
        return hinted

    try:
        from langdetect import detect_langs

        ranked = detect_langs(sample[:4000])
        if ranked:
            best = ranked[0]
            return {
                "language": best.lang.split("-")[0],
                "confidence": float(best.prob),
                "method": "langdetect",
            }
    except Exception:
        pass

    scripted = _script_language(sample)
    if scripted:
        return scripted
    return {"language": "en", "confidence": 0.4, "method": "default"}
