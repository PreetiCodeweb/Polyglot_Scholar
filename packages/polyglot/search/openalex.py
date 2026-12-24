"""OpenAlex works adapter."""

from __future__ import annotations

from packages.polyglot.config import OPENALEX_MAILTO
from packages.polyglot.http import request_json

from .schema import PaperHit


def _inverted_abstract(index: dict | None) -> str:
    if not index:
        return ""
    positions: list[tuple[int, str]] = []
    for word, locs in index.items():
        for loc in locs:
            positions.append((int(loc), word))
    return " ".join(word for _, word in sorted(positions))


def search_openalex(query: str, limit: int = 8) -> list[PaperHit]:
    data = request_json(
        "GET",
        "https://api.openalex.org/works",
        source="openalex",
        params={"search": query, "per-page": limit, "mailto": OPENALEX_MAILTO},
    )
    hits: list[PaperHit] = []
    for item in data.get("results", []) if isinstance(data, dict) else []:
        ids = item.get("ids") or {}
        doi = (item.get("doi") or ids.get("doi") or "")
        doi = doi.replace("https://doi.org/", "") or None
        authors = []
        for authorship in item.get("authorships") or []:
            name = ((authorship.get("author") or {}).get("display_name"))
            if name:
                authors.append(name)
        oa = item.get("open_access") or {}
        hits.append(
            PaperHit(
                title=item.get("display_name") or "Untitled",
                source="openalex",
                authors=authors,
                year=str(item.get("publication_year")) if item.get("publication_year") else None,
                abstract=_inverted_abstract(item.get("abstract_inverted_index")),
                doi=doi,
                arxiv_id=(ids.get("arxiv") or "").replace("https://arxiv.org/abs/", "") or None,
                url=item.get("id"),
                pdf_url=oa.get("oa_url"),
                venue=((item.get("primary_location") or {}).get("source") or {}).get("display_name"),
                cited_by=item.get("cited_by_count"),
            )
        )
    return hits
