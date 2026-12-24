"""Federated academic discovery across arXiv, Semantic Scholar, OpenAlex, Unpaywall."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed

from packages.polyglot.cache import cache_get, cache_set
from packages.polyglot.config import SEARCH_TIMEOUT_SECONDS
from packages.polyglot.db import SessionLocal
from packages.polyglot.models import SearchCache
from packages.polyglot.translation.detect import detect_language

from .arxiv import search_arxiv
from .openalex import search_openalex
from .schema import PaperHit
from .scrape import scrape_landing
from .semantic_scholar import search_semantic_scholar
from .unpaywall import resolve_unpaywall


def _merge(hits: list[PaperHit]) -> list[PaperHit]:
    merged: dict[str, PaperHit] = {}
    for hit in hits:
        key = hit.key()
        current = merged.get(key)
        if current is None:
            merged[key] = hit
            continue
        if not current.abstract and hit.abstract:
            current.abstract = hit.abstract
        if not current.pdf_url and hit.pdf_url:
            current.pdf_url = hit.pdf_url
        if not current.doi and hit.doi:
            current.doi = hit.doi
        if not current.arxiv_id and hit.arxiv_id:
            current.arxiv_id = hit.arxiv_id
        if not current.url and hit.url:
            current.url = hit.url
        if (hit.cited_by or 0) > (current.cited_by or 0):
            current.cited_by = hit.cited_by
        current.source = f"{current.source}+{hit.source}" if hit.source not in current.source else current.source
    return list(merged.values())


def resolve_open_pdf(hit: PaperHit, scrape: bool = True) -> PaperHit:
    if hit.pdf_url:
        hit.oa_status = hit.oa_status or "open"
        return hit
    if hit.doi:
        try:
            resolved = resolve_unpaywall(hit.doi)
            hit.pdf_url = resolved.get("pdf_url") or hit.pdf_url
            hit.url = hit.url or resolved.get("landing_url")
            hit.oa_status = "open" if resolved.get("is_oa") else "closed"
        except Exception:
            pass
    if not hit.pdf_url and hit.arxiv_id:
        hit.pdf_url = f"https://arxiv.org/pdf/{hit.arxiv_id}.pdf"
        hit.oa_status = "open"
    if scrape and not hit.pdf_url and hit.url:
        scraped = scrape_landing(hit.url)
        if scraped.get("pdf_url"):
            hit.pdf_url = scraped["pdf_url"]
        hit.oa_status = scraped.get("oa_status") or hit.oa_status or "unknown"
        if scraped.get("text") and not hit.abstract:
            hit.abstract = scraped["text"][:1200]
        if scraped.get("text"):
            hit.scraped_text = scraped["text"]
    if not hit.oa_status:
        hit.oa_status = "open" if hit.pdf_url else "unknown"
    return hit


def _db_search_get(query: str) -> dict | None:
    session = SessionLocal()
    try:
        row = (
            session.query(SearchCache)
            .filter(SearchCache.query == query[:1024], SearchCache.source == "federated")
            .order_by(SearchCache.created_at.desc())
            .first()
        )
        return row.payload if row else None
    except Exception:
        return None
    finally:
        session.close()


def _db_search_set(query: str, payload: dict) -> None:
    session = SessionLocal()
    try:
        session.add(SearchCache(query=query[:1024], source="federated", payload=payload, score=1.0))
        session.commit()
    except Exception:
        session.rollback()
    finally:
        session.close()


def discover_papers(query: str, limit: int = 8) -> dict:
    cache_key = f"search:{query.strip().lower()}:{limit}"
    cached = cache_get(cache_key) or _db_search_get(query.strip().lower())
    if isinstance(cached, dict) and cached.get("results") is not None:
        cached["cached"] = True
        return cached

    errors: dict[str, str] = {}
    collected: list[PaperHit] = []
    sources = (
        ("arxiv", search_arxiv),
        ("semantic_scholar", search_semantic_scholar),
        ("openalex", search_openalex),
    )
    pool = ThreadPoolExecutor(max_workers=3)
    futures = {pool.submit(fn, query, limit): name for name, fn in sources}
    try:
        for future in as_completed(futures, timeout=SEARCH_TIMEOUT_SECONDS):
            name = futures[future]
            try:
                collected.extend(future.result(timeout=1))
            except Exception as exc:
                errors[name] = str(exc)
    except TimeoutError:
        for future, name in futures.items():
            if not future.done():
                errors[name] = "timeout"
                future.cancel()
    finally:
        pool.shutdown(wait=False, cancel_futures=True)

    merged = _merge(collected)
    merged.sort(key=lambda h: (h.pdf_url is None, -(h.cited_by or 0), h.title.lower()))
    results = []
    for hit in merged[: max(limit * 2, 10)]:
        if hit.arxiv_id and not hit.pdf_url:
            hit.pdf_url = f"https://arxiv.org/pdf/{hit.arxiv_id}.pdf"
        hit.oa_status = hit.oa_status or ("open" if hit.pdf_url else "unknown")
        payload = hit.to_dict()
        detected = detect_language((hit.abstract or hit.title or "")[:800])
        payload["language"] = detected.get("language") or "en"
        payload["oa_status"] = hit.oa_status
        results.append(payload)
    result = {
        "query": query,
        "results": results,
        "errors": errors,
        "sources": ["arxiv", "semantic_scholar", "openalex", "unpaywall", "scrape"],
        "cached": False,
    }
    if results:
        cache_set(cache_key, result, ttl_seconds=60 * 30)
        _db_search_set(query.strip().lower(), result)
    return result
