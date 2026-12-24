"""Document ingestion: upload, parse, language detect, translate, organize."""

from __future__ import annotations

import json
import re
import shutil
import uuid
from pathlib import Path

from packages.polyglot.artifacts.paths import paper_paths
from packages.polyglot.artifacts.runners import (
    ToolError,
    organize_paper,
    parse_pdf,
    prepare_paper_local_contract,
    render_pages,
)
from packages.polyglot.config import MAX_UPLOAD_BYTES, PAPERS_DIR, UPLOAD_DIR, ensure_dirs
from packages.polyglot.ingest.local_parse import parse_pdf_locally
from packages.polyglot.translation.detect import detect_language
from packages.polyglot.translation.service import translate_paper, translate_text


def _slug(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", value).strip("-").lower()
    return slug[:60] or uuid.uuid4().hex[:10]


def save_upload(filename: str, content: bytes) -> Path:
    ensure_dirs()
    if len(content) > MAX_UPLOAD_BYTES:
        raise ValueError(f"PDF exceeds {MAX_UPLOAD_BYTES} bytes")
    if not content.startswith(b"%PDF"):
        raise ValueError("Uploaded file is not a PDF")
    paper_id = f"{_slug(Path(filename).stem)[:50]}-{uuid.uuid4().hex[:8]}"
    paper_dir = PAPERS_DIR / paper_id
    paper_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = paper_dir / f"{_slug(Path(filename).stem) or 'paper'}.pdf"
    pdf_path.write_bytes(content)
    upload_copy = UPLOAD_DIR / f"{paper_id}.pdf"
    shutil.copyfile(pdf_path, upload_copy)
    return pdf_path


def _first_title(markdown: str, fallback: str) -> str:
    for line in markdown.splitlines():
        clean = re.sub(r"[#*_]+", "", line).strip()
        if "http://" in clean or "https://" in clean or clean.startswith("["):
            continue
        if len(clean) > 8:
            return clean[:240]
    return fallback


def _write_working_copies(paths, markdown: str, language: str) -> dict:
    paths.original_md.write_text(markdown, encoding="utf-8")
    translated = translate_paper(markdown, language)
    english = translated["text"]
    engine = translated["engine"]
    status = translated["status"]
    if language != "en" and status == "failed":
        english = markdown
    paths.english_md.write_text(english, encoding="utf-8")
    # Keep an English working copy at the parser markdown path.
    paths.mathpix_md.parent.mkdir(parents=True, exist_ok=True)
    paths.mathpix_md.write_text(english if language != "en" else markdown, encoding="utf-8")
    original_title = _first_title(markdown, paths.pdf.stem.replace("-", " "))
    english_title = original_title if language == "en" else _first_title(english, original_title)
    if language != "en" and english_title == original_title:
        title_tr = translate_text(original_title, language, "en")
        if title_tr.get("status") != "failed":
            english_title = title_tr["text"][:240]
    payload = {
        "language": language,
        "english_engine": engine,
        "translation_status": "skipped" if language == "en" else status,
        "original_title": original_title,
        "english_title": english_title,
        "original_md": str(paths.original_md),
        "english_md": str(paths.english_md),
        "skill_md": str(paths.mathpix_md),
        "partial": status in {"partial", "failed"} and language != "en",
    }
    paths.language_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def write_text_pdf(pdf_path: str | Path, text: str, title: str = "Scraped paper") -> Path:
    import pymupdf

    path = Path(pdf_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open()
    remaining = f"{title}\n\n{text or ''}".strip() or title
    while remaining:
        page = doc.new_page()
        chunk = remaining[:3500]
        page.insert_textbox(pymupdf.Rect(40, 40, 560, 760), chunk, fontsize=11)
        remaining = remaining[3500:]
    doc.save(str(path))
    doc.close()
    return path


def ingest_scraped_text(paper_dir: str | Path, text: str, title: str, paper_id: str | None = None) -> dict:
    directory = Path(paper_dir)
    directory.mkdir(parents=True, exist_ok=True)
    pdf_path = directory / "scraped.pdf"
    write_text_pdf(pdf_path, text, title=title)
    return ingest_pdf(pdf_path, paper_id=paper_id)


def ingest_pdf(pdf_path: str | Path, paper_id: str | None = None) -> dict:
    pdf = Path(pdf_path).expanduser().resolve()
    paths = paper_paths(pdf.parent, pdf)
    prepare_paper_local_contract(paths)
    render_pages(pdf)

    parser_used = "local"
    try:
        parse_pdf(pdf, parser="auto")
        parser_used = "mathpix" if paths.mathpix_md.exists() else "mineru"
    except ToolError:
        parse_pdf_locally(pdf, paths.mathpix_md)
        parser_used = "local"

    markdown = ""
    if paths.mathpix_md.exists():
        markdown = paths.mathpix_md.read_text(encoding="utf-8", errors="ignore")
    elif paths.mineru_md.exists():
        markdown = paths.mineru_md.read_text(encoding="utf-8", errors="ignore")
        paths.mathpix_md.parent.mkdir(parents=True, exist_ok=True)
        paths.mathpix_md.write_text(markdown, encoding="utf-8")
    if not markdown.strip():
        markdown = parse_pdf_locally(pdf, paths.mathpix_md)
    if not markdown.strip():
        raise RuntimeError(f"PDF parse produced no text: {pdf}")

    detected = detect_language(markdown[:5000])
    language = str(detected["language"])
    copies = _write_working_copies(paths, markdown, language)

    try:
        organize_paper(pdf, force=True)
    except ToolError as exc:
        raise RuntimeError(f"Paper organization failed: {exc}") from exc

    if not paths.sections_dir.exists() or not any(paths.sections_dir.glob("*.md")):
        raise RuntimeError(f"Organization produced no section files in {paths.sections_dir}")
    if not paths.references_json.exists():
        raise RuntimeError(f"Organization did not write {paths.references_json}")

    return {
        "paper_id": paper_id or paths.paper_dir.name,
        "paper_dir": str(paths.paper_dir),
        "pdf_path": str(pdf),
        "title": copies.get("english_title") or copies.get("original_title"),
        "original_title": copies.get("original_title"),
        "english_title": copies.get("english_title"),
        "language": language,
        "language_confidence": detected.get("confidence"),
        "parser": parser_used,
        "translation_status": copies.get("translation_status"),
        "translation_engine": copies.get("english_engine"),
        "partial": copies.get("partial"),
        "working_copies": copies,
        "references_path": str(paths.references_json),
        "sections_dir": str(paths.sections_dir),
    }
