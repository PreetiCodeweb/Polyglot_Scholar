"""Persist paper PDFs in the database and restore them onto disk."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy.orm import Session

from packages.polyglot.config import PAPERS_DIR, ensure_dirs
from packages.polyglot.db import SessionLocal
from packages.polyglot.models import Paper, PaperFile


def persist_paper_pdf(session: Session, paper: Paper, content: bytes | None = None) -> None:
    pdf_path = Path(paper.pdf_path) if paper.pdf_path else None
    payload = content
    if payload is None and pdf_path is not None and pdf_path.exists():
        payload = pdf_path.read_bytes()
    if not payload:
        return
    filename = pdf_path.name if pdf_path is not None and pdf_path.name else "paper.pdf"
    stored = session.get(PaperFile, paper.id)
    if stored is None:
        session.add(PaperFile(paper_id=paper.id, filename=filename[:512], pdf_bytes=payload))
    else:
        stored.filename = filename[:512]
        stored.pdf_bytes = payload
    session.commit()


def restore_library_files() -> int:
    """Rewrite missing paper PDFs from database storage after a disk wipe."""
    ensure_dirs()
    session = SessionLocal()
    restored = 0
    try:
        papers = session.query(Paper).all()
        for paper in papers:
            paper_dir = PAPERS_DIR / paper.id
            paper_dir.mkdir(parents=True, exist_ok=True)
            current = Path(paper.pdf_path) if paper.pdf_path else None
            if current is not None and current.exists():
                if session.get(PaperFile, paper.id) is None:
                    persist_paper_pdf(session, paper)
                if paper.paper_dir != str(paper_dir) or paper.pdf_path != str(current):
                    paper.paper_dir = str(paper_dir)
                    paper.pdf_path = str(current)
                    session.commit()
                continue
            stored = session.get(PaperFile, paper.id)
            if stored is None or not stored.pdf_bytes:
                continue
            filename = stored.filename or "paper.pdf"
            target = paper_dir / filename
            target.write_bytes(stored.pdf_bytes)
            paper.paper_dir = str(paper_dir)
            paper.pdf_path = str(target)
            session.commit()
            restored += 1
        return restored
    finally:
        session.close()
