"""arXiv API adapter."""

from __future__ import annotations

import time
import xml.etree.ElementTree as ET

import requests

from packages.polyglot.http import ExternalAPIError

from .schema import PaperHit

ATOM = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


def search_arxiv(query: str, limit: int = 8) -> list[PaperHit]:
    last_error: Exception | None = None
    response = None
    for attempt in range(3):
        response = requests.get(
            "https://export.arxiv.org/api/query",
            params={"search_query": f"all:{query}", "start": 0, "max_results": limit},
            timeout=12,
        )
        if response.status_code == 429:
            time.sleep(2)
            last_error = ExternalAPIError("arxiv", response.text[:200], 429)
            continue
        response.raise_for_status()
        break
    else:
        raise last_error or ExternalAPIError("arxiv", "rate limited", 429)
    assert response is not None
    root = ET.fromstring(response.text)
    hits: list[PaperHit] = []
    for entry in root.findall("atom:entry", ATOM):
        raw_id = (entry.findtext("atom:id", default="", namespaces=ATOM) or "").rsplit("/", 1)[-1]
        arxiv_id = raw_id.replace("abs/", "")
        pdf_url = None
        for link in entry.findall("atom:link", ATOM):
            if link.attrib.get("title") == "pdf" or link.attrib.get("type") == "application/pdf":
                pdf_url = link.attrib.get("href")
        authors = [
            (author.findtext("atom:name", default="", namespaces=ATOM) or "").strip()
            for author in entry.findall("atom:author", ATOM)
        ]
        published = entry.findtext("atom:published", default="", namespaces=ATOM) or ""
        hits.append(
            PaperHit(
                title=" ".join((entry.findtext("atom:title", default="", namespaces=ATOM) or "").split()),
                source="arxiv",
                authors=[a for a in authors if a],
                year=published[:4] or None,
                abstract=" ".join((entry.findtext("atom:summary", default="", namespaces=ATOM) or "").split()),
                arxiv_id=arxiv_id,
                url=f"https://arxiv.org/abs/{arxiv_id}",
                pdf_url=pdf_url or f"https://arxiv.org/pdf/{arxiv_id}.pdf",
            )
        )
    return hits
