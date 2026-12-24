"""Extract structured findings from an English working copy."""

from __future__ import annotations

import re

from packages.polyglot.artifacts.paths import paper_paths
from packages.polyglot.models import Paper

METHOD_HINTS = ("method", "approach", "algorithm", "framework", "we propose", "we introduce", "pipeline")
DATASET_HINTS = ("dataset", "corpus", "benchmark", "we evaluate on", "trained on", "we used a set", "experiment used")
METRIC_HINTS = ("accuracy", "f1", "bleu", "rouge", "precision", "recall", "auc", "error rate")
LIMIT_HINTS = ("limitation", "limitations", "future work", "we leave", "open problem")


def _clean_markdown(text: str) -> str:
    cleaned = re.sub(r"^#{1,6}\s*", "", text or "", flags=re.M)
    cleaned = cleaned.replace("#", " ")
    return re.sub(r"\s+", " ", cleaned).strip()


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", _clean_markdown(text))
    return [part.strip() for part in parts if len(part.strip()) > 12]


def _pick(sentences: list[str], hints: tuple[str, ...], fallback: str = "") -> str:
    for sentence in sentences:
        lowered = sentence.lower()
        if any(hint in lowered for hint in hints):
            return sentence[:320]
    return fallback[:320]


def _section_body(sections: list[tuple[str, str]], names: tuple[str, ...]) -> str:
    for heading, body in sections:
        lowered = heading.lower()
        if any(name in lowered for name in names) and body.strip():
            return _clean_markdown(body)[:320]
    return ""


def extract_paper_findings(paper: Paper) -> dict:
    paths = paper_paths(paper.paper_dir)
    english = ""
    original = ""
    if paths.english_md.exists():
        english = paths.english_md.read_text(encoding="utf-8", errors="ignore")
    if paths.original_md.exists():
        original = paths.original_md.read_text(encoding="utf-8", errors="ignore")
    text = english or original
    abstract = ""
    tables: list[str] = []
    sections: list[str] = []
    section_bodies: list[tuple[str, str]] = []
    current = []
    heading = "body"
    heading_re = re.compile(
        r"^(?:#{1,6}\s+)?(?:the\s+)?(?P<head>abstract|summary|methods?|methodology|data and metrics|limitations?)\b[:.\s]*(?P<rest>.*)$",
        re.I,
    )
    md_heading_re = re.compile(r"^#{1,6}\s+(?P<head>.+)$")
    for line in text.splitlines():
        stripped = line.strip()
        heading_match = heading_re.match(stripped)
        md_match = md_heading_re.match(stripped)
        if heading_match or md_match:
            if current:
                body = "\n".join(current).strip()
                sections.append(heading)
                section_bodies.append((heading, body))
                if "abstract" in heading.lower() or heading.lower() == "summary":
                    if not abstract:
                        abstract = _clean_markdown(body)[:800]
                if "|" in body and body.count("|") >= 4:
                    tables.append(body[:500])
            if heading_match:
                heading = heading_match.group("head")
                rest = heading_match.group("rest").strip()
                current = [rest] if rest else []
            else:
                heading = md_match.group("head").strip()
                current = []
        else:
            current.append(line)
            if stripped.startswith("|"):
                tables.append(stripped[:240])
    if current:
        body = "\n".join(current).strip()
        sections.append(heading)
        section_bodies.append((heading, body))
        if ("abstract" in heading.lower() or heading.lower() == "summary") and not abstract:
            abstract = _clean_markdown(body)[:800]
    sentences = _sentences(text)
    if not abstract:
        abstract = " ".join(sentences[:2])[:800]
    method = _section_body(section_bodies, ("method", "approach")) or _pick(sentences, METHOD_HINTS, abstract)
    dataset = _section_body(section_bodies, ("data", "dataset", "experiment")) or _pick(
        sentences, DATASET_HINTS, "Not stated in retrieved text"
    )
    metric = _pick(sentences, METRIC_HINTS, "Not stated in retrieved text")
    limitation = _section_body(section_bodies, ("limitation", "future work")) or _pick(
        sentences, LIMIT_HINTS, "Not stated in retrieved text"
    )
    findings = {
        "paper_id": paper.id,
        "paper": paper.english_title or paper.title,
        "original_title": paper.original_title or paper.title,
        "english_title": paper.english_title or paper.title,
        "original_language": paper.language or "en",
        "year": paper.year or "",
        "method": method,
        "dataset": dataset,
        "metric": metric,
        "limitation": limitation,
        "abstract": abstract,
        "sections": sections[:20],
        "tables": tables[:8],
        "translation_status": paper.translation_status,
        "partial": paper.translation_status in {"partial", "failed"},
        "oa_status": paper.oa_status,
        "landing_url": paper.landing_url,
        "pdf_url": paper.pdf_url,
        "doi": paper.doi,
        "arxiv_id": paper.arxiv_id,
    }
    extra = dict(paper.extra or {})
    extra["findings"] = findings
    paper.extra = extra
    return findings


def extract_library_findings(papers: list[Paper]) -> list[dict]:
    return [extract_paper_findings(paper) for paper in papers]
