"""Job persistence with optional Redis queueing and status cache."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from packages.polyglot.cache import cache_get, cache_set, redis_client
from packages.polyglot.db import SessionLocal
from packages.polyglot.models import Job

QUEUE_KEY = "polyglot:jobs"


def _job_payload(job: Job) -> dict:
    return {
        "id": job.id,
        "kind": job.kind,
        "status": job.status,
        "paper_id": job.paper_id,
        "result": job.result,
        "error": job.error,
    }


def enqueue(kind: str, payload: dict, paper_id: str | None = None) -> Job:
    session = SessionLocal()
    try:
        job = Job(
            id=uuid.uuid4().hex,
            kind=kind,
            status="queued",
            paper_id=paper_id,
            payload=payload,
        )
        session.add(job)
        session.commit()
        session.refresh(job)
        cache_set(f"job:{job.id}", _job_payload(job), ttl_seconds=3600)
        client = redis_client()
        async_jobs = False
        try:
            import os
            async_jobs = os.environ.get("POLYGLOT_ASYNC_JOBS", "0") == "1"
        except Exception:
            async_jobs = False
        if client is not None and async_jobs:
            client.rpush(QUEUE_KEY, job.id)
        else:
            process_job(job.id)
            session.refresh(job)
        cache_set(f"job:{job.id}", _job_payload(job), ttl_seconds=3600)
        return job
    finally:
        session.close()


def get_job(job_id: str) -> Job | None:
    session = SessionLocal()
    try:
        return session.get(Job, job_id)
    finally:
        session.close()


def process_job(job_id: str) -> Job | None:
    from packages.polyglot.orchestrator import run_job

    session = SessionLocal()
    try:
        job = session.get(Job, job_id)
        if job is None:
            return None
        job.status = "running"
        job.updated_at = datetime.now(timezone.utc)
        session.commit()
        cache_set(f"job:{job.id}", _job_payload(job), ttl_seconds=3600)
        try:
            result = run_job(session, job)
            job.result = result
            job.status = "done"
            job.error = ""
        except Exception as exc:
            job.status = "error"
            job.error = str(exc)
        job.updated_at = datetime.now(timezone.utc)
        session.commit()
        session.refresh(job)
        cache_set(f"job:{job.id}", _job_payload(job), ttl_seconds=3600)
        return job
    finally:
        session.close()


def worker_loop() -> None:
    client = redis_client()
    if client is None:
        raise RuntimeError("Redis is required for the background worker")
    while True:
        item = client.blpop(QUEUE_KEY, timeout=5)
        if not item:
            continue
        job_id = item[1] if isinstance(item[1], str) else item[1].decode()
        process_job(job_id)
