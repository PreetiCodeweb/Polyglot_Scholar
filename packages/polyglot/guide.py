"""Reading-guide helpers: selectable PDF blocks and passage explanations."""

from __future__ import annotations

import json
import re
from pathlib import Path

from packages.polyglot.artifacts.paths import paper_paths
from packages.polyglot.models import Paper
from packages.polyglot.synthesis.reader import DATASET_HINTS, LIMIT_HINTS, METHOD_HINTS, METRIC_HINTS
from packages.polyglot.translation.detect import detect_language
from packages.polyglot.translation.service import translate_text

GUIDE_CACHE_NAME = "blocks.json"
PAGE_DPI = 200

ROLE_HINTS = {
    "title": (),
    "abstract": (
        "abstract",
        "summary",
        "resumen",
        "résumé",
        "zusammenfassung",
        "摘要",
        "सारांश",
        "要旨",
    ),
    "method": (
        "method",
        "methods",
        "methodology",
        "approach",
        "metodo",
        "método",
        "方法",
        " विधि",
        "विधि",
        "方法論",
    ),
    "data": (
        "data",
        "dataset",
        "metric",
        "metrics",
        "results",
        "experiment",
        "datos",
        "metricas",
        "métricas",
        "数据",
        "指标",
        "डेटा",
        "मीट्रिक",
        "結果",
    ),
    "limitation": (
        "limitation",
        "limitations",
        "future work",
        "limitacion",
        "limitaciones",
        "limitación",
        "局限",
        "局限性",
        "सीमा",
        "सीमाएँ",
        "限界",
    ),
}

ROLE_EXPLANATIONS = {
    "title": "This is the paper title. It names the topic of the study.",
    "abstract": "This is the abstract or summary. It tells you the question, the approach, and the main result in a short form.",
    "method": "This is the methods part. It explains how the study was done, including the approach or pipeline.",
    "data": "This is the data, results, or metrics part. It reports what was measured and the numbers the paper uses as evidence.",
    "limitation": "This is the limitations part. It says what the study could not do and what future work remains.",
    "body": "This passage continues the paper. Read the English translation to see what this part is saying.",
}

INSTRUCTIONS = [
    "This is a reading guide for this paper.",
    "Select any sentence or paragraph on the left.",
    "The right panel will name the section, explain what that part is doing, and show the English translation.",
]


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def _guide_dir(paper_dir: Path) -> Path:
    path = paper_dir / "metadata" / "guide"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _page_image_path(paper_dir: Path, page: int) -> Path | None:
    name = f"page-{page:03d}.png"
    for folder in (paper_dir / "metadata" / "page", paper_dir / "display" / "pages"):
        candidate = folder / name
        if candidate.exists():
            return candidate
    return None


def _ensure_page_images(pdf_path: Path, paper_dir: Path) -> None:
    import pymupdf

    page_dir = paper_dir / "metadata" / "page"
    page_dir.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(str(pdf_path))
    try:
        scale = PAGE_DPI / 72.0
        matrix = pymupdf.Matrix(scale, scale)
        for index, page in enumerate(doc, start=1):
            target = page_dir / f"page-{index:03d}.png"
            if target.exists():
                continue
            pix = page.get_pixmap(matrix=matrix, alpha=False)
            pix.save(str(target))
    finally:
        doc.close()


def _extract_pdf_pages(pdf_path: Path) -> list[dict]:
    import pymupdf

    doc = pymupdf.open(str(pdf_path))
    pages: list[dict] = []
    try:
        for index, page in enumerate(doc, start=1):
            blocks = []
            raw_blocks = page.get_text("blocks") or []
            for block_index, block in enumerate(raw_blocks):
                if len(block) < 5:
                    continue
                text = _normalize(str(block[4] or ""))
                if not text:
                    continue
                if len(block) > 6 and int(block[6]) != 0:
                    continue
                blocks.append(
                    {
                        "id": f"p{index}-b{block_index}",
                        "page": index,
                        "text": text,
                        "bbox": [round(float(block[0]), 2), round(float(block[1]), 2), round(float(block[2]), 2), round(float(block[3]), 2)],
                    }
                )
            pages.append(
                {
                    "page": index,
                    "width": round(float(page.rect.width), 2),
                    "height": round(float(page.rect.height), 2),
                    "blocks": blocks,
                }
            )
    finally:
        doc.close()
    return pages


def _fallback_sections(original: str) -> list[dict]:
    sections = []
    chunks = [part.strip() for part in re.split(r"\n\s*\n", original or "") if part.strip()]
    if not chunks and original.strip():
        chunks = [original.strip()]
    for index, chunk in enumerate(chunks, start=1):
        sections.append({"id": f"fallback-{index}", "page": 1, "text": _normalize(chunk), "bbox": None})
    return sections


def load_guide_map(paper: Paper) -> dict:
    paper_dir = Path(paper.paper_dir)
    pdf_path = Path(paper.pdf_path)
    paths = paper_paths(paper_dir, pdf_path if pdf_path.exists() else None)
    cache_path = _guide_dir(paper_dir) / GUIDE_CACHE_NAME
    pdf_mtime = pdf_path.stat().st_mtime if pdf_path.exists() else 0
    if cache_path.exists():
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            if cached.get("pdf_mtime") == pdf_mtime and cached.get("pages"):
                return cached
        except Exception:
            pass

    if pdf_path.exists():
        _ensure_page_images(pdf_path, paper_dir)
        pages = _extract_pdf_pages(pdf_path)
    else:
        pages = []

    original = ""
    if paths.original_md.exists():
        original = paths.original_md.read_text(encoding="utf-8", errors="ignore")
    has_text = any(page.get("blocks") for page in pages)
    fallback = [] if has_text else _fallback_sections(original)
    payload = {
        "pdf_mtime": pdf_mtime,
        "pages": pages,
        "fallback_sections": fallback,
        "has_text_layer": has_text,
    }
    cache_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def guide_payload(paper: Paper) -> dict:
    mapping = load_guide_map(paper)
    pages = []
    for page in mapping.get("pages") or []:
        page_num = int(page["page"])
        image_path = _page_image_path(Path(paper.paper_dir), page_num)
        pages.append(
            {
                "page": page_num,
                "width": page.get("width") or 595,
                "height": page.get("height") or 842,
                "image_url": f"/api/papers/{paper.id}/guide/pages/{page_num}" if image_path else None,
                "blocks": page.get("blocks") or [],
            }
        )
    return {
        "paper_id": paper.id,
        "title": paper.english_title or paper.title,
        "original_title": paper.original_title or paper.title,
        "english_title": paper.english_title or paper.title,
        "language": paper.language or "en",
        "translation_status": paper.translation_status,
        "instructions": INSTRUCTIONS,
        "has_text_layer": bool(mapping.get("has_text_layer")),
        "pages": pages,
        "fallback_sections": mapping.get("fallback_sections") or [],
    }


def page_image_file(paper: Paper, page: int) -> Path:
    paper_dir = Path(paper.paper_dir)
    pdf_path = Path(paper.pdf_path)
    if pdf_path.exists():
        _ensure_page_images(pdf_path, paper_dir)
    path = _page_image_path(paper_dir, page)
    if path is None:
        raise FileNotFoundError(f"Page image {page} not found")
    return path


def _paragraphs(markdown: str) -> list[str]:
    parts = [part.strip() for part in re.split(r"\n\s*\n", markdown or "") if part.strip()]
    if parts:
        return parts
    return [markdown.strip()] if markdown and markdown.strip() else []


def _role_from_text(text: str) -> str | None:
    sample = _normalize(text).lower()
    if not sample:
        return None
    first = sample[:80]
    for role, hints in ROLE_HINTS.items():
        if role == "title":
            continue
        if any(first.startswith(hint.lower()) or f" {hint.lower()} " in f" {first} " for hint in hints):
            return role
    english = sample
    if any(hint in english for hint in LIMIT_HINTS):
        return "limitation"
    if any(hint in english for hint in METRIC_HINTS) or any(hint in english for hint in DATASET_HINTS):
        return "data"
    if any(hint in english for hint in METHOD_HINTS):
        return "method"
    return None


def _best_overlap(selection: str, candidates: list[str]) -> int | None:
    needle = _normalize(selection).lower()
    if not needle:
        return None
    best_idx = None
    best_score = 0
    for idx, candidate in enumerate(candidates):
        hay = _normalize(candidate).lower()
        if not hay:
            continue
        if needle in hay or hay in needle:
            score = min(len(needle), len(hay))
        else:
            tokens = [tok for tok in re.findall(r"\w+", needle) if len(tok) > 2]
            score = sum(1 for tok in tokens if tok in hay)
        if score > best_score:
            best_score = score
            best_idx = idx
    if best_idx is None or best_score <= 0:
        return None
    return best_idx


def _section_label(role: str, heading: str) -> str:
    labels = {
        "title": "Title",
        "abstract": "Abstract",
        "method": "Methods",
        "data": "Data and metrics",
        "limitation": "Limitations",
        "body": heading or "Body",
    }
    return labels.get(role, heading or "Body")


def explain_passage(paper: Paper, text: str, block_id: str | None = None) -> dict:
    selection = _normalize(text)
    if not selection:
        raise ValueError("Select a sentence or paragraph first")

    paths = paper_paths(paper.paper_dir, paper.pdf_path if Path(paper.pdf_path).exists() else None)
    original_md = paths.original_md.read_text(encoding="utf-8", errors="ignore") if paths.original_md.exists() else ""
    english_md = paths.english_md.read_text(encoding="utf-8", errors="ignore") if paths.english_md.exists() else ""
    original_parts = _paragraphs(original_md)
    english_parts = _paragraphs(english_md)

    mapping = load_guide_map(paper)
    blocks = [block for page in mapping.get("pages") or [] for block in page.get("blocks") or []]
    if not blocks:
        blocks = mapping.get("fallback_sections") or []
    matched_block = next((block for block in blocks if block.get("id") == block_id), None)
    if matched_block and not selection:
        selection = _normalize(matched_block.get("text") or "")

    detected = detect_language(selection)
    language = str(detected.get("language") or paper.language or "en")
    if paper.language and paper.language != "en" and language == "en" and detected.get("method") == "default":
        language = paper.language

    translation = translate_text(selection, language, "en")
    english_text = translation.get("text") or selection
    if language == "en":
        english_text = selection

    original_idx = _best_overlap(selection, original_parts)
    english_working = ""
    heading = ""
    if original_idx is not None:
        heading = original_parts[original_idx].splitlines()[0][:120]
        if original_idx < len(english_parts):
            english_working = _normalize(english_parts[original_idx])
        elif english_parts:
            english_working = _normalize(english_parts[min(original_idx, len(english_parts) - 1)])
    elif english_parts:
        english_idx = _best_overlap(english_text, english_parts)
        if english_idx is not None:
            english_working = _normalize(english_parts[english_idx])
            heading = english_parts[english_idx].splitlines()[0][:120]

    role = _role_from_text(selection) or _role_from_text(heading) or _role_from_text(english_text) or _role_from_text(english_working)
    if role is None and matched_block and blocks and matched_block.get("id") == blocks[0].get("id") and len(selection) < 80:
        role = "title"
    if role is None:
        role = "body"

    section = _section_label(role, heading)
    explanation = ROLE_EXPLANATIONS[role]
    if english_working and english_working.lower() != english_text.lower():
        explanation = f"{explanation} The English working copy for this part says: {english_working}"
    elif english_text:
        explanation = f"{explanation} In English, this passage says: {english_text}"

    return {
        "paper_id": paper.id,
        "block_id": block_id,
        "original_text": selection,
        "language": language,
        "english_text": english_text,
        "translation_status": translation.get("status") or ("skipped" if language == "en" else "ok"),
        "translation_engine": translation.get("engine") or ("identity" if language == "en" else ""),
        "section": section,
        "role": role,
        "explanation": explanation,
        "english_working_copy": english_working,
        "already_english": language == "en",
    }
