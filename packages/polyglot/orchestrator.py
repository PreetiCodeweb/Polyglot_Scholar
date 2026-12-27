"""Research orchestration: detect, plan, search, translate, retrieve, brief, verify, write."""

from __future__ import annotations

import uuid
from pathlib import Path

from sqlalchemy.orm import Session

from packages.polyglot.config import AUTO_IMPORT_LIMIT, PAPERS_DIR
from packages.polyglot.http import download_bytes
from packages.polyglot.ingest.analysis import persist_paper_analysis
from packages.polyglot.ingest.pipeline import ingest_pdf, ingest_scraped_text, save_upload
from packages.polyglot.models import Conversation, Job, Message, Paper, QueryRecord
from packages.polyglot.storage import persist_paper_pdf
from packages.polyglot.retrieval.hybrid import hybrid_search, index_chunks
from packages.polyglot.search.discovery import discover_papers, resolve_open_pdf
from packages.polyglot.search.schema import PaperHit
from packages.polyglot.synthesis.engine import answer_query, plan_query
from packages.polyglot.synthesis.reader import extract_library_findings
from packages.polyglot.translation.detect import detect_language
from packages.polyglot.translation.service import translate_preserving_citations


def apply_ingest_result(session: Session, paper: Paper, result: dict) -> None:
    paper.title = result.get("english_title") or result.get("title") or paper.title
    paper.original_title = result.get("original_title") or paper.original_title or paper.title
    paper.english_title = result.get("english_title") or paper.english_title or paper.title
    paper.language = result.get("language") or paper.language
    paper.translation_status = result.get("translation_status") or paper.translation_status
    paper.translation_engine = result.get("translation_engine") or paper.translation_engine
    paper.status = "parsed"
    paper.extra = {**(paper.extra or {}), "ingest": result}
    session.commit()
    persist_paper_analysis(session, paper)
    index_chunks(session, paper)
    persist_paper_pdf(session, paper)
    paper.status = "ready"
    session.commit()


def run_job(session: Session, job: Job) -> dict:
    if job.kind == "ingest":
        result = ingest_pdf(job.payload["pdf_path"], paper_id=job.paper_id)
        paper = session.get(Paper, job.paper_id) if job.paper_id else None
        if paper:
            apply_ingest_result(session, paper, result)
        return result
    raise ValueError(f"Unknown job kind: {job.kind}")


def _already_imported(session: Session, hit: dict) -> Paper | None:
    if hit.get("doi"):
        paper = session.query(Paper).filter(Paper.doi == hit["doi"]).first()
        if paper:
            return paper
    if hit.get("arxiv_id"):
        paper = session.query(Paper).filter(Paper.arxiv_id == hit["arxiv_id"]).first()
        if paper:
            return paper
    title = (hit.get("title") or "").strip().lower()
    if title:
        for paper in session.query(Paper).all():
            if (paper.title or "").strip().lower() == title or (paper.original_title or "").strip().lower() == title:
                return paper
    return None


def import_hit(session: Session, hit_data: dict) -> Paper | None:
    existing = _already_imported(session, hit_data)
    if existing:
        return existing
    hit = resolve_open_pdf(
        PaperHit(
            title=hit_data.get("title") or "Untitled",
            source=hit_data.get("source") or "discovery",
            doi=hit_data.get("doi"),
            arxiv_id=hit_data.get("arxiv_id"),
            pdf_url=hit_data.get("pdf_url"),
            abstract=hit_data.get("abstract") or "",
            authors=hit_data.get("authors") or [],
            year=hit_data.get("year"),
            url=hit_data.get("url"),
            oa_status=hit_data.get("oa_status"),
        ),
        scrape=True,
    )
    if not hit.pdf_url and not hit.scraped_text:
        return None
    if hit.pdf_url:
        content = download_bytes(hit.pdf_url, source="pdf")
        pdf_path = save_upload(f"{hit.arxiv_id or hit.title}.pdf", content)
        paper_id = pdf_path.parent.name
        paper_dir = str(pdf_path.parent)
        pdf_path_str = str(pdf_path)
    else:
        from packages.polyglot.ingest.pipeline import _slug
        import uuid

        paper_id = f"{_slug(hit.title)[:50]}-{uuid.uuid4().hex[:8]}"
        paper_dir_path = PAPERS_DIR / paper_id
        paper_dir_path.mkdir(parents=True, exist_ok=True)
        pdf_path = paper_dir_path / "scraped.pdf"
        paper_dir = str(paper_dir_path)
        pdf_path_str = str(pdf_path)
    paper = Paper(
        id=paper_id,
        title=hit.title,
        original_title=hit.title,
        english_title=hit.title,
        source=(hit.source if hit.pdf_url else f"{hit.source}+scrape")[:64],
        doi=hit.doi,
        arxiv_id=hit.arxiv_id,
        landing_url=hit.url,
        pdf_url=hit.pdf_url,
        oa_status=hit.oa_status or ("open" if hit.pdf_url or hit.scraped_text else "unknown"),
        paper_dir=paper_dir,
        pdf_path=pdf_path_str,
        abstract=hit.abstract or (hit.scraped_text[:1200] if hit.scraped_text else ""),
        authors=", ".join(hit.authors or []),
        year=hit.year,
        status="uploaded",
        translation_status="pending",
    )
    session.add(paper)
    session.commit()
    persist_paper_pdf(session, paper)
    if hit.pdf_url:
        result = ingest_pdf(pdf_path, paper_id=paper.id)
    else:
        result = ingest_scraped_text(paper_dir, hit.scraped_text, hit.title, paper_id=paper.id)
        paper.pdf_path = str(Path(paper_dir) / "scraped.pdf")
    apply_ingest_result(session, paper, result)
    return paper


def _paper_summary(paper: Paper) -> dict:
    return {
        "id": paper.id,
        "title": paper.title,
        "original_title": paper.original_title or paper.title,
        "english_title": paper.english_title or paper.title,
        "language": paper.language,
        "translation_status": paper.translation_status,
        "oa_status": paper.oa_status,
        "year": paper.year,
        "partial": paper.translation_status in {"partial", "failed"},
    }


def run_research_turn(
    session: Session,
    query: str,
    conversation_id: str | None = None,
    paper_ids: list[str] | None = None,
    auto_discover: bool = True,
) -> dict:
    detected = detect_language(query)
    language = str(detected["language"])
    english_query = query if language == "en" else translate_preserving_citations(query, language, "en")["text"]
    plan = plan_query(english_query)

    if conversation_id:
        conversation = session.get(Conversation, conversation_id)
        if conversation is None:
            raise FileNotFoundError("conversation not found")
    else:
        conversation = Conversation(
            id=uuid.uuid4().hex,
            title=query[:80],
            user_language=language,
        )
        session.add(conversation)
        session.commit()

    session.add(
        QueryRecord(
            id=uuid.uuid4().hex,
            conversation_id=conversation.id,
            original_query=query,
            english_query=english_query,
            language=language,
            intent=plan["intent"],
        )
    )
    session.add(
        Message(
            id=uuid.uuid4().hex,
            conversation_id=conversation.id,
            role="user",
            content=query,
            language=language,
        )
    )
    session.commit()

    discovery = None
    imported: list[str] = []
    selected_ids = list(paper_ids or [])
    if auto_discover:
        discovery = discover_papers(english_query, limit=6)
        for hit in discovery.get("results") or []:
            if len(imported) >= AUTO_IMPORT_LIMIT:
                break
            if not hit.get("pdf_url") and not hit.get("url"):
                continue
            try:
                paper = import_hit(session, hit)
            except Exception:
                session.rollback()
                paper = None
            if paper and paper.id not in selected_ids:
                selected_ids.append(paper.id)
                imported.append(paper.id)

    hits = hybrid_search(
        session,
        english_query,
        paper_ids=selected_ids or None,
        limit=8,
        original_query=query,
    )
    papers = []
    if selected_ids:
        papers = session.query(Paper).filter(Paper.id.in_(selected_ids)).all()
    elif hits:
        ids = list({hit["paper_id"] for hit in hits})
        papers = session.query(Paper).filter(Paper.id.in_(ids)).all()
    else:
        papers = session.query(Paper).filter(Paper.status == "ready").all()
        hits = hybrid_search(session, english_query, paper_ids=[p.id for p in papers] or None, limit=8, original_query=query)

    findings = extract_library_findings(papers)
    for paper in papers:
        session.add(paper)
    session.commit()

    synthesis = answer_query(query, hits, user_language=language, findings=findings)
    papers_used = [_paper_summary(paper) for paper in papers]
    extra = {
        "intent": synthesis["intent"],
        "plan": synthesis["plan"],
        "verification": synthesis["verification"],
        "engine": synthesis["engine"],
        "discovery": discovery,
        "english_query": english_query,
        "comparison_table": synthesis["comparison_table"],
        "source_appendix": synthesis["source_appendix"],
        "papers_used": papers_used,
        "imported": imported,
        "partial": synthesis["partial"] or any(item["partial"] for item in papers_used),
        "unsupported": synthesis["unsupported"],
        "findings": findings,
    }
    conversation.extra = extra
    assistant = Message(
        id=uuid.uuid4().hex,
        conversation_id=conversation.id,
        role="assistant",
        content=synthesis["answer"],
        language=language,
        citations=synthesis["citations"],
        extra=extra,
    )
    session.add(assistant)
    session.commit()
    return {
        "conversation_id": conversation.id,
        "language": language,
        "english_query": english_query,
        "intent": synthesis["intent"],
        "hits": hits,
        "discovery": discovery,
        "imported": imported,
        "papers_used": papers_used,
        "synthesis": synthesis,
    }
