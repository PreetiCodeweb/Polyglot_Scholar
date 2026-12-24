"""Verify generated claims against original and English passages."""

from __future__ import annotations

import re

HEADER_PREFIXES = (
    "evidence-grounded answer",
    "summary grounded",
    "comparison of retrieved",
    "comparison brief",
    "literature brief",
    "gap brief",
    "gaps suggested",
    "respuesta basada",
    "resumen basado",
    "informe comparativo",
    "partial translation",
    "the compared papers",
    "query:",
)


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[\w\u00C0-\u024F\u0400-\u04FF\u4e00-\u9fff]{3,}", text.lower())}


def _overlap(claim: str, source: str) -> float:
    sent_tokens = _tokens(claim)
    if not sent_tokens:
        return 0.0
    return len(sent_tokens & _tokens(source)) / max(len(sent_tokens), 1)


def verify_claims(answer: str, passages: list[dict]) -> list[dict]:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", answer) if len(s.strip()) > 40]
    results = []
    for idx, sentence in enumerate(sentences, start=1):
        lowered = sentence.lower()
        if any(lowered.startswith(prefix) for prefix in HEADER_PREFIXES):
            continue
        best = None
        best_en = 0.0
        best_original = 0.0
        for passage in passages:
            english = passage.get("text_en") or ""
            original = passage.get("text_original") or english
            en_overlap = _overlap(sentence, english)
            original_overlap = _overlap(sentence, original)
            score = max(en_overlap, original_overlap)
            if score > max(best_en, best_original):
                best_en = en_overlap
                best_original = original_overlap
                best = passage
        supported = max(best_en, best_original) >= 0.22
        cited = bool(re.search(r"\[\d+\]", sentence))
        status = "pass" if supported else "unsupported"
        if supported and not cited:
            status = "weak"
        results.append(
            {
                "id": idx,
                "claim": sentence,
                "status": status,
                "overlap_en": round(best_en, 3),
                "overlap_original": round(best_original, 3),
                "overlap": round(max(best_en, best_original), 3),
                "paper_id": None if best is None else best.get("paper_id"),
                "section": None if best is None else best.get("section"),
                "quote": None
                if best is None
                else (best.get("text_original") or best.get("text_en") or "")[:400],
                "quote_en": None if best is None else (best.get("text_en") or "")[:400],
            }
        )
    return results
