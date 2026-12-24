"""Load organized paper artifacts into Polyglot Scholar tables."""

from __future__ import annotations

import json
import re
from pathlib import Path

from sqlalchemy.orm import Session

from packages.polyglot.artifacts.paths import paper_paths
from packages.polyglot.models import Paper, PaperReference, PaperSection


class AnalysisLoadError(RuntimeError):
    """Raised when organized paper artifacts cannot be loaded."""


def _heading_from_markdown(text: str, fallback: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        heading = re.sub(r"^\s{0,3}#{1,6}\s+", "", stripped)
        heading = re.sub(r"[*_]+", "", heading).strip()
        return heading[:1024] or fallback
    return fallback


def load_section_files(paper_dir: str | Path) -> list[dict]:
    paths = paper_paths(paper_dir)
    if not paths.sections_dir.exists():
        raise AnalysisLoadError(f"Sections directory missing: {paths.sections_dir}")
    files = sorted(paths.sections_dir.glob("*.md"))
    if not files:
        raise AnalysisLoadError(f"No section markdown files in {paths.sections_dir}")

    sections: list[dict] = []
    for ordinal, path in enumerate(files, start=1):
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise AnalysisLoadError(f"Failed to read section {path.name}: {exc}") from exc
        if not text.strip():
            raise AnalysisLoadError(f"Section file is empty: {path.name}")
        sections.append(
            {
                "slug": path.stem,
                "heading": _heading_from_markdown(text, path.stem),
                "ordinal": ordinal,
                "text": text,
                "source_path": str(path),
            }
        )
    return sections


def load_reference_file(paper_dir: str | Path) -> list[dict]:
    paths = paper_paths(paper_dir)
    if not paths.references_json.exists():
        raise AnalysisLoadError(f"references.json missing: {paths.references_json}")
    try:
        payload = json.loads(paths.references_json.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise AnalysisLoadError(f"references.json is not valid JSON: {exc}") from exc
    if not isinstance(payload, list):
        raise AnalysisLoadError("references.json must contain a list of reference objects")

    references: list[dict] = []
    seen: set[str] = set()
    for ordinal, item in enumerate(payload, start=1):
        if not isinstance(item, dict):
            raise AnalysisLoadError(f"Reference entry {ordinal} is not an object")
        ref_id = str(item.get("id") or "").strip()
        raw_text = str(item.get("raw_text") or "").strip()
        if not ref_id:
            raise AnalysisLoadError(f"Reference entry {ordinal} is missing id")
        if not raw_text:
            raise AnalysisLoadError(f"Reference {ref_id} is missing raw_text")
        if ref_id in seen:
            raise AnalysisLoadError(f"Duplicate reference id in references.json: {ref_id}")
        seen.add(ref_id)
        year = item.get("year")
        references.append(
            {
                "ref_id": ref_id,
                "ordinal": ordinal,
                "year": None if year in (None, "") else str(year),
                "raw_text": raw_text,
            }
        )
    return references


def persist_paper_analysis(session: Session, paper: Paper) -> dict:
    """Replace stored sections and references for one paper from disk artifacts."""
    sections = load_section_files(paper.paper_dir)
    references = load_reference_file(paper.paper_dir)

    session.query(PaperSection).filter(PaperSection.paper_id == paper.id).delete()
    session.query(PaperReference).filter(PaperReference.paper_id == paper.id).delete()
    session.flush()

    for item in sections:
        session.add(
            PaperSection(
                id=f"{paper.id}:{item['slug']}"[:160],
                paper_id=paper.id,
                slug=item["slug"],
                heading=item["heading"],
                ordinal=item["ordinal"],
                text=item["text"],
                source_path=item["source_path"],
            )
        )
    for item in references:
        session.add(
            PaperReference(
                id=f"{paper.id}:{item['ref_id']}"[:160],
                paper_id=paper.id,
                ref_id=item["ref_id"],
                ordinal=item["ordinal"],
                year=item["year"],
                raw_text=item["raw_text"],
            )
        )

    analysis = {
        "section_count": len(sections),
        "reference_count": len(references),
        "sections_dir": str(paper_paths(paper.paper_dir).sections_dir),
        "references_path": str(paper_paths(paper.paper_dir).references_json),
    }
    paper.extra = {**(paper.extra or {}), "analysis": analysis}
    session.commit()
    return analysis


def paper_analysis_payload(paper: Paper) -> dict:
    ingest = (paper.extra or {}).get("ingest") or {}
    analysis = (paper.extra or {}).get("analysis") or {}
    sections = [
        {
            "id": row.id,
            "slug": row.slug,
            "heading": row.heading,
            "ordinal": row.ordinal,
            "text": row.text,
            "source_path": row.source_path,
        }
        for row in paper.sections
    ]
    references = [
        {
            "id": row.id,
            "ref_id": row.ref_id,
            "ordinal": row.ordinal,
            "year": row.year,
            "raw_text": row.raw_text,
        }
        for row in paper.references
    ]
    return {
        "language": paper.language,
        "language_confidence": ingest.get("language_confidence"),
        "parser": ingest.get("parser"),
        "section_count": analysis.get("section_count", len(sections)),
        "reference_count": analysis.get("reference_count", len(references)),
        "sections": sections,
        "references": references,
    }
