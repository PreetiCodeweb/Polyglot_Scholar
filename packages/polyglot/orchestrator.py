"""Research orchestration: detect, plan, search, translate, retrieve, brief, verify, write."""

from __future__ import annotations

import uuid
from pathlib import Path

from sqlalchemy.orm import Session

from packages.polyglot.config import PAPERS_DIR
from packages.polyglot.http import download_bytes
from packages.polyglot.ingest.analysis import persist_paper_analysis
from packages.polyglot.ingest.pipeline import ingest_pdf, ingest_scraped_text, save_upload
from packages.polyglot.models import Chunk, Conversation, Job, Message, Paper, QueryRecord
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


def _prepare_query(query: str) -> tuple[str, str, dict]:
    detected = detect_language(query)
    language = str(detected["language"])
    english_query = query if language == "en" else translate_preserving_citations(query, language, "en")["text"]
    return language, english_query, plan_query(english_query)


def searchable_paper_ids(session: Session, paper_ids: list[str] | None = None) -> list[str]:
    query = session.query(Paper.id).filter(Paper.status == "ready")
    if paper_ids:
        query = query.filter(Paper.id.in_(paper_ids))
    ready_ids = [row[0] for row in query.all()]
    if paper_ids and not ready_ids:
        ready_ids = [row[0] for row in session.query(Paper.id).filter(Paper.status == "ready").all()]
    if not ready_ids:
        return []
    chunked = {
        row[0]
        for row in session.query(Chunk.paper_id).filter(Chunk.paper_id.in_(ready_ids)).distinct().all()
    }
    selected = [paper_id for paper_id in ready_ids if paper_id in chunked]
    if selected:
        return selected
    if paper_ids:
        return searchable_paper_ids(session, None)
    return []


def _conversation_messages(session: Session, conversation_id: str) -> list[Message]:
    return (
        session.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
        .all()
    )


def conversation_has_answer(messages: list[Message]) -> bool:
    return any(message.role == "assistant" and (message.content or "").strip() for message in messages)


def conversation_summary(session: Session, conversation: Conversation) -> dict:
    messages = _conversation_messages(session, conversation.id)
    user = next((message for message in messages if message.role == "user"), None)
    assistant = next((message for message in reversed(messages) if message.role == "assistant"), None)
    extra = conversation.extra or {}
    answer = (assistant.content if assistant else "") or ""
    return {
        "id": conversation.id,
        "title": conversation.title,
        "user_language": conversation.user_language,
        "created_at": conversation.created_at.isoformat() if conversation.created_at else None,
        "kind": extra.get("kind") or "ask",
        "query": (user.content if user else conversation.title) or conversation.title,
        "answer": answer,
        "answer_preview": answer[:280],
        "has_answer": bool(answer.strip()),
    }


def _empty_synthesis(query: str, language: str, english_query: str, answer: str) -> dict:
    return {
        "query": query,
        "query_language": language,
        "english_query": english_query,
        "intent": "answer",
        "plan": {"intent": "answer", "steps": []},
        "answer": answer,
        "answer_en": answer,
        "citations": [],
        "verification": [],
        "comparison_table": [],
        "source_appendix": [],
        "findings": [],
        "engine": "error",
        "translation_engine": "identity",
        "partial": True,
        "unsupported": [],
    }


def _save_assistant(
    session: Session,
    conversation: Conversation,
    language: str,
    content: str,
    extra: dict,
    citations: list | None = None,
) -> None:
    conversation.extra = extra
    session.add(
        Message(
            id=uuid.uuid4().hex,
            conversation_id=conversation.id,
            role="assistant",
            content=content,
            language=language,
            citations=citations or [],
            extra=extra,
        )
    )
    session.commit()


def _answer_from_library(
    session: Session,
    query: str,
    language: str,
    english_query: str,
    paper_ids: list[str] | None = None,
    auto_discover: bool = False,
) -> dict:
    discovery = discover_papers(english_query, limit=6) if auto_discover else None
    selected_ids = searchable_paper_ids(session, paper_ids)
    hits = (
        hybrid_search(
            session,
            english_query,
            paper_ids=selected_ids,
            limit=8,
            original_query=query,
        )
        if selected_ids
        else []
    )
    papers = session.query(Paper).filter(Paper.id.in_(selected_ids)).all() if selected_ids else []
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
        "imported": [],
        "partial": synthesis["partial"] or any(item["partial"] for item in papers_used),
        "unsupported": synthesis["unsupported"],
        "findings": findings,
        "kind": "ask",
    }
    return {
        "hits": hits,
        "discovery": discovery,
        "papers_used": papers_used,
        "synthesis": synthesis,
        "extra": extra,
    }


def _finish_research_answer(
    session: Session,
    conversation: Conversation,
    query: str,
    language: str,
    english_query: str,
    paper_ids: list[str] | None = None,
    auto_discover: bool = False,
    extra_updates: dict | None = None,
) -> dict:
    try:
        result = _answer_from_library(
            session,
            query,
            language,
            english_query,
            paper_ids=paper_ids,
            auto_discover=auto_discover,
        )
        extra = {**(conversation.extra or {}), **result["extra"], **(extra_updates or {})}
        _save_assistant(
            session,
            conversation,
            language,
            result["synthesis"]["answer"],
            extra,
            result["synthesis"]["citations"],
        )
        return {
            "conversation_id": conversation.id,
            "language": language,
            "english_query": english_query,
            "intent": result["synthesis"]["intent"],
            "hits": result["hits"],
            "discovery": extra.get("discovery"),
            "imported": [],
            "papers_used": result["papers_used"],
            "synthesis": result["synthesis"],
        }
    except Exception as exc:
        session.rollback()
        conversation = session.get(Conversation, conversation.id) or conversation
        answer = f"The brief could not be completed from the library. {exc}"
        synthesis = _empty_synthesis(query, language, english_query, answer)
        extra = {
            **(conversation.extra or {}),
            **(extra_updates or {}),
            "kind": (extra_updates or {}).get("kind") or (conversation.extra or {}).get("kind") or "ask",
            "english_query": english_query,
            "partial": True,
            "error": str(exc),
        }
        _save_assistant(session, conversation, language, answer, extra)
        return {
            "conversation_id": conversation.id,
            "language": language,
            "english_query": english_query,
            "intent": "answer",
            "hits": [],
            "discovery": extra.get("discovery"),
            "imported": [],
            "papers_used": [],
            "synthesis": synthesis,
        }


def run_research_turn(
    session: Session,
    query: str,
    conversation_id: str | None = None,
    paper_ids: list[str] | None = None,
    auto_discover: bool = True,
) -> dict:
    language, english_query, plan = _prepare_query(query)

    if conversation_id:
        conversation = session.get(Conversation, conversation_id)
        if conversation is None:
            raise FileNotFoundError("conversation not found")
    else:
        conversation = Conversation(
            id=uuid.uuid4().hex,
            title=query[:80],
            user_language=language,
            extra={"kind": "ask"},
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
    return _finish_research_answer(
        session,
        conversation,
        query,
        language,
        english_query,
        paper_ids=paper_ids,
        auto_discover=auto_discover,
        extra_updates={"kind": "ask"},
    )


def record_search_session(
    session: Session,
    query: str,
    language: str,
    english_query: str,
    discovery: dict,
) -> dict:
    conversation = Conversation(
        id=uuid.uuid4().hex,
        title=query[:80],
        user_language=language,
        extra={"kind": "discover", "discovery": discovery, "english_query": english_query},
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
            intent="search",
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
    result = _finish_research_answer(
        session,
        conversation,
        query,
        language,
        english_query,
        paper_ids=None,
        auto_discover=False,
        extra_updates={"kind": "discover", "discovery": discovery, "english_query": english_query},
    )
    titles = [hit.get("title") for hit in (discovery.get("results") or []) if hit.get("title")]
    if titles:
        conversation = session.get(Conversation, conversation.id) or conversation
        messages = _conversation_messages(session, conversation.id)
        assistant = next((message for message in reversed(messages) if message.role == "assistant"), None)
        if assistant:
            paper_lines = "\n".join(f"- {title}" for title in titles[:8])
            assistant.content = f"{assistant.content}\n\nPapers found:\n{paper_lines}"
            session.add(assistant)
            session.commit()
            result["synthesis"]["answer"] = assistant.content
    result["conversation_id"] = conversation.id
    return result


def complete_unanswered_conversation(session: Session, conversation: Conversation) -> Conversation:
    messages = _conversation_messages(session, conversation.id)
    if conversation_has_answer(messages):
        return conversation
    user_messages = [message for message in messages if message.role == "user" and (message.content or "").strip()]
    if not user_messages:
        return conversation
    query = user_messages[-1].content
    extra = dict(conversation.extra or {})
    language, english_query, _plan = _prepare_query(query)
    conversation.user_language = language
    session.add(conversation)
    session.commit()
    _finish_research_answer(
        session,
        conversation,
        query,
        language,
        english_query,
        paper_ids=None,
        auto_discover=False,
        extra_updates={
            "kind": extra.get("kind") or "ask",
            "discovery": extra.get("discovery"),
            "english_query": english_query,
        },
    )
    return session.get(Conversation, conversation.id) or conversation
