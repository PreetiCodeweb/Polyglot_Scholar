"""Register already-parsed papers that are present on disk."""

from __future__ import annotations

import json
import re
from pathlib import Path

from packages.polyglot.artifacts.paths import paper_paths
from packages.polyglot.config import PAPERS_DIR
from packages.polyglot.db import SessionLocal
from packages.polyglot.ingest.analysis import persist_paper_analysis
from packages.polyglot.models import Paper
from packages.polyglot.retrieval.hybrid import index_chunks
from packages.polyglot.storage import persist_paper_pdf
from packages.polyglot.translation.detect import detect_language


def _language_payload(paper_dir: Path) -> dict:
    path = paper_dir / "metadata" / "language.json"
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def _clean_title(value: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", value or "")
    text = re.sub(r"[#*_]+", "", text).strip()
    return text


def _usable_title(value: str) -> bool:
    text = _clean_title(value)
    lowered = text.lower()
    if len(text) < 12:
        return False
    if "http://" in lowered or "https://" in lowered:
        return False
    if "permission to reproduce" in lowered or lowered.startswith("provided "):
        return False
    return True


def _heading_title(paper_dir: Path) -> str:
    for name in ("english.md", "full.md", "original.md"):
        path = paper_dir / "metadata" / "paper" / name
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            clean = _clean_title(line)
            if _usable_title(clean):
                return clean[:240]
    return ""


def _paper_language(paper_dir: Path, meta: dict) -> str:
    language = str(meta.get("language") or "en").split("-")[0]
    sample = ""
    original = paper_dir / "metadata" / "paper" / "original.md"
    if original.exists():
        sample = original.read_text(encoding="utf-8", errors="ignore")[:5000]
    if sample:
        detected = str(detect_language(sample).get("language") or language)
        if language in {"", "en", "ko"} and detected:
            language = detected
    return language[:16]


def seed_library() -> int:
    if not PAPERS_DIR.exists():
        return 0
    session = SessionLocal()
    added = 0
    try:
        for paper_dir in sorted(PAPERS_DIR.iterdir()):
            if not paper_dir.is_dir():
                continue
            if session.get(Paper, paper_dir.name) is not None:
                continue
            try:
                paths = paper_paths(paper_dir)
            except Exception:
                continue
            if not paths.pdf.exists():
                continue
            meta = _language_payload(paper_dir)
            heading = _heading_title(paper_dir)
            raw_title = str(meta.get("english_title") or meta.get("original_title") or "")
            title = heading or (_clean_title(raw_title) if _usable_title(raw_title) else paths.pdf.stem.replace("-", " "))
            original_title = str(meta.get("original_title") or title)
            if not _usable_title(original_title):
                original_title = title
            paper = Paper(
                id=paper_dir.name[:64],
                title=title[:1024],
                original_title=_clean_title(original_title)[:1024],
                english_title=title[:1024],
                source="library",
                oa_status="library",
                language=_paper_language(paper_dir, meta),
                translation_status=str(meta.get("translation_status") or "complete")[:32],
                translation_engine=str(meta.get("english_engine") or "")[:64],
                status="parsed",
                paper_dir=str(paths.paper_dir),
                pdf_path=str(paths.pdf),
            )
            session.add(paper)
            session.commit()
            persist_paper_pdf(session, paper)
            try:
                persist_paper_analysis(session, paper)
                index_chunks(session, paper)
                paper.status = "ready"
                session.commit()
            except Exception:
                paper.status = "parsed"
                session.commit()
            added += 1
        return added
    finally:
        session.close()
