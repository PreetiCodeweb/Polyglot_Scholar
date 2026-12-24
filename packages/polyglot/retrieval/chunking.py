"""Section-aware chunking from original and English working copies."""

from __future__ import annotations

import re
from pathlib import Path

from packages.polyglot.artifacts.paths import paper_paths

MAX_CHARS = 1200
OVERLAP = 150


def _split_long(text: str) -> list[str]:
    text = text.strip()
    if len(text) <= MAX_CHARS:
        return [text] if text else []
    parts: list[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + MAX_CHARS)
        if end < len(text):
            cut = text.rfind(" ", start + MAX_CHARS // 2, end)
            if cut > start:
                end = cut
        parts.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - OVERLAP, start + 1)
    return [p for p in parts if p]


def _split_sections(markdown: str) -> list[tuple[str, str]]:
    if not markdown.strip():
        return []
    parts = re.split(r"(?m)(?=^#{1,6}\s)", markdown)
    sections: list[tuple[str, str]] = []
    for index, part in enumerate(parts, start=1):
        clean = part.strip()
        if not clean:
            continue
        heading = clean.splitlines()[0]
        slug = re.sub(r"[^a-zA-Z0-9]+", "-", heading).strip("-").lower()[:80] or f"section-{index}"
        sections.append((slug, clean))
    return sections or [("body", markdown.strip())]


def _pair_sections(original: str, english: str) -> list[tuple[str, str, str]]:
    original_sections = _split_sections(original)
    english_sections = _split_sections(english)
    if original_sections and english_sections and len(original_sections) == len(english_sections):
        return [
            (english_sections[idx][0], original_sections[idx][1], english_sections[idx][1])
            for idx in range(len(english_sections))
        ]
    if english_sections:
        paired = []
        for idx, (slug, text_en) in enumerate(english_sections):
            text_original = original_sections[idx][1] if idx < len(original_sections) else text_en
            paired.append((slug, text_original, text_en))
        return paired
    if original_sections:
        return [(slug, text, text) for slug, text in original_sections]
    return []


def chunk_paper(paper_dir: str | Path, language: str = "en", title: str = "") -> list[dict]:
    paths = paper_paths(paper_dir)
    original = ""
    english = ""
    if paths.original_md.exists():
        original = paths.original_md.read_text(encoding="utf-8", errors="ignore")
    if paths.english_md.exists():
        english = paths.english_md.read_text(encoding="utf-8", errors="ignore")
    if not english and paths.full_md.exists():
        english = paths.full_md.read_text(encoding="utf-8", errors="ignore")
    if not original:
        original = english

    paired = _pair_sections(original, english)
    if not paired and paths.sections_dir.exists():
        for path in sorted(paths.sections_dir.glob("*.md")):
            text = path.read_text(encoding="utf-8", errors="ignore")
            paired.append((path.stem, text, text))

    chunks: list[dict] = []
    ordinal = 0
    paper_title = title or paths.stem.replace("-", " ")
    for section, original_text, english_text in paired:
        original_parts = _split_long(re.sub(r"\n{3,}", "\n\n", original_text))
        english_parts = _split_long(re.sub(r"\n{3,}", "\n\n", english_text))
        count = max(len(original_parts), len(english_parts), 1)
        for idx in range(count):
            text_en = english_parts[idx] if idx < len(english_parts) else (english_parts[-1] if english_parts else "")
            text_original = (
                original_parts[idx] if idx < len(original_parts) else (original_parts[-1] if original_parts else text_en)
            )
            if not text_en and not text_original:
                continue
            ordinal += 1
            chunks.append(
                {
                    "id": f"{paths.paper_dir.name}-{ordinal:04d}",
                    "section": section,
                    "ordinal": ordinal,
                    "text_en": text_en or text_original,
                    "text_original": text_original or text_en,
                    "paper_title": paper_title,
                    "language": language or "en",
                    "token_count": len((text_en or text_original).split()),
                }
            )
    return chunks
