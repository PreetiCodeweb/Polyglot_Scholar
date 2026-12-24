"""Semantic Scholar Graph API adapter."""

from __future__ import annotations

from packages.polyglot.config import SEMANTIC_SCHOLAR_API_KEY
from packages.polyglot.http import request_json

from .schema import PaperHit


def search_semantic_scholar(query: str, limit: int = 8) -> list[PaperHit]:
    headers = {}
    if SEMANTIC_SCHOLAR_API_KEY:
        headers["x-api-key"] = SEMANTIC_SCHOLAR_API_KEY
    data = request_json(
        "GET",
        "https://api.semanticscholar.org/graph/v1/paper/search",
        source="semantic_scholar",
        headers=headers,
        params={
            "query": query,
            "limit": limit,
            "fields": "title,abstract,year,authors,externalIds,url,venue,citationCount,openAccessPdf",
        },
    )
    hits: list[PaperHit] = []
    for item in data.get("data", []) if isinstance(data, dict) else []:
        ids = item.get("externalIds") or {}
        pdf = (item.get("openAccessPdf") or {}).get("url")
        hits.append(
            PaperHit(
                title=item.get("title") or "Untitled",
                source="semantic_scholar",
                authors=[a.get("name", "") for a in item.get("authors") or [] if a.get("name")],
                year=str(item["year"]) if item.get("year") else None,
                abstract=item.get("abstract") or "",
                doi=ids.get("DOI"),
                arxiv_id=ids.get("ArXiv"),
                url=item.get("url"),
                pdf_url=pdf,
                venue=item.get("venue"),
                cited_by=item.get("citationCount"),
            )
        )
    return hits
