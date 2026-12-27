"""Polyglot HTTP API."""

from __future__ import annotations

import sys
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from sqlalchemy.orm import joinedload
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from packages.polyglot.cache import cache_status
from packages.polyglot.config import CORS_ORIGINS, DATABASE_URL, ensure_dirs
from packages.polyglot.db import SessionLocal, init_db
from packages.polyglot.ingest.pipeline import save_upload
from packages.polyglot.jobs.queue import enqueue, get_job
from packages.polyglot.ingest.analysis import paper_analysis_payload
from packages.polyglot.models import Conversation, Job, Message, Paper, Report
from packages.polyglot.orchestrator import (
    complete_unanswered_conversation,
    conversation_summary,
    import_hit,
    record_search_session,
    run_research_turn,
)
from packages.polyglot.reports.export import export_report
from packages.polyglot.guide import explain_passage, guide_payload, page_image_file
from packages.polyglot.search.discovery import discover_papers
from packages.polyglot.seed import seed_library
from packages.polyglot.storage import persist_paper_pdf, restore_library_files
from packages.polyglot.translation.detect import detect_language
from packages.polyglot.translation.service import translate_preserving_citations

ensure_dirs()
init_db()
restore_library_files()
seed_library()

app = FastAPI(title="Polyglot", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

WEB_DIST = ROOT / "apps" / "web" / "dist"


class QueryIn(BaseModel):
    query: str
    conversation_id: str | None = None
    paper_ids: list[str] = Field(default_factory=list)
    auto_discover: bool = True


class SearchIn(BaseModel):
    query: str
    limit: int = 8


class ImportIn(BaseModel):
    title: str
    pdf_url: str | None = None
    url: str | None = None
    doi: str | None = None
    arxiv_id: str | None = None
    abstract: str = ""
    authors: list[str] = Field(default_factory=list)
    year: str | None = None
    source: str = "discovery"
    oa_status: str | None = None


class ReportIn(BaseModel):
    conversation_id: str
    kind: str = "pdf"


class GuideExplainIn(BaseModel):
    text: str
    block_id: str | None = None
    page: int | None = None


def _paper_out(paper: Paper) -> dict:
    return {
        "id": paper.id,
        "title": paper.title,
        "original_title": paper.original_title or paper.title,
        "english_title": paper.english_title or paper.title,
        "source": paper.source,
        "doi": paper.doi,
        "arxiv_id": paper.arxiv_id,
        "landing_url": paper.landing_url,
        "pdf_url": paper.pdf_url,
        "oa_status": paper.oa_status,
        "language": paper.language,
        "translation_status": paper.translation_status,
        "translation_engine": paper.translation_engine,
        "status": paper.status,
        "abstract": paper.abstract,
        "authors": paper.authors,
        "year": paper.year,
        "partial": paper.translation_status in {"partial", "failed"},
        "created_at": paper.created_at.isoformat() if paper.created_at else None,
    }


@app.get("/api/health")
def health():
    cache = cache_status()
    dialect = "postgresql" if DATABASE_URL.startswith("postgresql") else "sqlite"
    return {
        "ok": True,
        "service": "polyglot",
        "database": dialect,
        "redis": cache.get("redis"),
    }


@app.post("/api/query/detect")
def detect(body: SearchIn):
    detected = detect_language(body.query)
    language = str(detected["language"])
    english = body.query if language == "en" else translate_preserving_citations(body.query, language, "en")
    return {"detected": detected, "english": english}


@app.post("/api/search")
def search(body: SearchIn):
    detected = detect_language(body.query)
    language = str(detected["language"])
    query = body.query if language == "en" else translate_preserving_citations(body.query, language, "en")["text"]
    result = discover_papers(query, limit=body.limit)
    result["detected"] = detected
    result["english_query"] = query
    result["original_query"] = body.query
    session = SessionLocal()
    try:
        recorded = record_search_session(session, body.query, language, query, result)
        result["conversation_id"] = recorded.get("conversation_id")
        result["answer"] = (recorded.get("synthesis") or {}).get("answer") or ""
    except Exception:
        session.rollback()
    finally:
        session.close()
    return result


def _create_upload_paper(filename: str, content: bytes) -> dict:
    pdf_path = save_upload(filename, content)
    session = SessionLocal()
    try:
        paper = Paper(
            id=pdf_path.parent.name,
            title=Path(filename or pdf_path.name).stem,
            original_title=Path(filename or pdf_path.name).stem,
            source="upload",
            paper_dir=str(pdf_path.parent),
            pdf_path=str(pdf_path),
            status="uploaded",
            oa_status="uploaded",
            translation_status="pending",
        )
        session.add(paper)
        session.commit()
        persist_paper_pdf(session, paper, content)
        job = enqueue("ingest", {"pdf_path": str(pdf_path)}, paper_id=paper.id)
        session.refresh(paper)
        return {"paper": _paper_out(paper), "job_id": job.id}
    finally:
        session.close()


@app.post("/api/papers/upload")
async def upload_paper(file: UploadFile = File(...)):
    content = await file.read()
    try:
        return _create_upload_paper(file.filename or "paper.pdf", content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/papers/upload-batch")
async def upload_papers(files: list[UploadFile] = File(...)):
    uploaded = []
    for file in files:
        content = await file.read()
        try:
            uploaded.append(_create_upload_paper(file.filename or "paper.pdf", content))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"papers": uploaded}


@app.post("/api/papers/import")
def import_paper(body: ImportIn):
    session = SessionLocal()
    try:
        paper = import_hit(
            session,
            {
                "title": body.title,
                "pdf_url": body.pdf_url,
                "url": body.url,
                "doi": body.doi,
                "arxiv_id": body.arxiv_id,
                "abstract": body.abstract,
                "authors": body.authors,
                "year": body.year,
                "source": body.source,
                "oa_status": body.oa_status,
            },
        )
        if paper is None:
            raise HTTPException(
                status_code=400,
                detail="No open-access PDF URL available and scrape fallback was not allowed",
            )
        return {"paper": _paper_out(paper), "job_id": None, "status": paper.status}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        session.close()


@app.get("/api/papers")
def list_papers():
    session = SessionLocal()
    try:
        papers = session.query(Paper).order_by(Paper.created_at.desc()).all()
        return {"papers": [_paper_out(p) for p in papers]}
    finally:
        session.close()


@app.get("/api/papers/{paper_id}/guide")
def get_paper_guide(paper_id: str):
    session = SessionLocal()
    try:
        paper = session.get(Paper, paper_id)
        if paper is None:
            raise HTTPException(status_code=404, detail="Paper not found")
        try:
            return guide_payload(paper)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        session.close()


@app.post("/api/papers/{paper_id}/guide/explain")
def explain_paper_passage(paper_id: str, body: GuideExplainIn):
    session = SessionLocal()
    try:
        paper = session.get(Paper, paper_id)
        if paper is None:
            raise HTTPException(status_code=404, detail="Paper not found")
        try:
            return explain_passage(paper, body.text, block_id=body.block_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        session.close()


@app.get("/api/papers/{paper_id}/guide/pages/{page}")
def get_guide_page_image(paper_id: str, page: int):
    session = SessionLocal()
    try:
        paper = session.get(Paper, paper_id)
        if paper is None:
            raise HTTPException(status_code=404, detail="Paper not found")
        try:
            path = page_image_file(paper, page)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return FileResponse(path, media_type="image/png")
    finally:
        session.close()


@app.get("/api/papers/{paper_id}")
def get_paper(paper_id: str):
    session = SessionLocal()
    try:
        paper = session.execute(
            select(Paper)
            .options(joinedload(Paper.sections), joinedload(Paper.references))
            .where(Paper.id == paper_id)
        ).unique().scalar_one_or_none()
        if paper is None:
            raise HTTPException(status_code=404, detail="Paper not found")
        payload = _paper_out(paper)
        payload.update(paper_analysis_payload(paper))
        payload["findings"] = (paper.extra or {}).get("findings")
        return payload
    finally:
        session.close()


@app.get("/api/jobs/{job_id}")
def job_status(job_id: str):
    job = get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "id": job.id,
        "kind": job.kind,
        "status": job.status,
        "paper_id": job.paper_id,
        "result": job.result,
        "error": job.error,
    }


@app.post("/api/chat")
def chat(body: QueryIn):
    session = SessionLocal()
    try:
        return run_research_turn(
            session,
            body.query,
            conversation_id=body.conversation_id,
            paper_ids=body.paper_ids or None,
            auto_discover=body.auto_discover,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    finally:
        session.close()


@app.get("/api/conversations")
def list_conversations():
    session = SessionLocal()
    try:
        rows = session.query(Conversation).order_by(Conversation.created_at.desc()).all()
        return {"conversations": [conversation_summary(session, row) for row in rows]}
    finally:
        session.close()


@app.get("/api/conversations/{conversation_id}")
def get_conversation(conversation_id: str):
    session = SessionLocal()
    try:
        conversation = session.get(Conversation, conversation_id)
        if conversation is None:
            raise HTTPException(status_code=404, detail="Conversation not found")
        conversation = complete_unanswered_conversation(session, conversation)
        messages = (
            session.query(Message)
            .filter(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc())
            .all()
        )
        return {
            "id": conversation.id,
            "title": conversation.title,
            "user_language": conversation.user_language,
            "extra": conversation.extra or {},
            "messages": [
                {
                    "id": m.id,
                    "role": m.role,
                    "content": m.content,
                    "language": m.language,
                    "citations": m.citations,
                    "extra": m.extra,
                }
                for m in messages
            ],
        }
    finally:
        session.close()


@app.post("/api/reports")
def create_report(body: ReportIn):
    if body.kind not in {"pdf", "docx"}:
        raise HTTPException(status_code=400, detail="kind must be pdf or docx")
    session = SessionLocal()
    try:
        conversation = session.get(Conversation, body.conversation_id)
        if conversation is None:
            raise HTTPException(status_code=404, detail="Conversation not found")
        messages = (
            session.query(Message)
            .filter(Message.conversation_id == conversation.id)
            .order_by(Message.created_at.asc())
            .all()
        )
        payload = {
            "title": conversation.title,
            "user_language": conversation.user_language,
            "extra": conversation.extra or {},
            "messages": [
                {
                    "role": m.role,
                    "content": m.content,
                    "citations": m.citations,
                    "extra": m.extra,
                }
                for m in messages
            ],
        }
        report_id = uuid.uuid4().hex
        path = export_report(payload, report_id, body.kind)
        report = Report(id=report_id, conversation_id=conversation.id, kind=body.kind, path=str(path))
        session.add(report)
        session.commit()
        return {"id": report.id, "kind": report.kind, "path": report.path}
    finally:
        session.close()


@app.get("/api/reports/{report_id}/download")
def download_report(report_id: str):
    session = SessionLocal()
    try:
        report = session.get(Report, report_id)
        if report is None or not Path(report.path).exists():
            raise HTTPException(status_code=404, detail="Report not found")
        media = "application/pdf" if report.kind == "pdf" else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        return FileResponse(report.path, media_type=media, filename=Path(report.path).name)
    finally:
        session.close()


if WEB_DIST.exists():
    assets_dir = WEB_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="web-assets")

    @app.get("/")
    def spa_index():
        return FileResponse(WEB_DIST / "index.html")

    @app.get("/{full_path:path}")
    def spa_fallback(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = (WEB_DIST / full_path).resolve()
        dist_root = WEB_DIST.resolve()
        if dist_root in candidate.parents and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(WEB_DIST / "index.html")

