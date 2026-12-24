"""Unpaywall open-access PDF resolver."""

from __future__ import annotations

from packages.polyglot.config import UNPAYWALL_EMAIL
from packages.polyglot.http import request_json


def resolve_unpaywall(doi: str) -> dict:
    doi = doi.replace("https://doi.org/", "").strip()
    data = request_json(
        "GET",
        f"https://api.unpaywall.org/v2/{doi}",
        source="unpaywall",
        params={"email": UNPAYWALL_EMAIL},
    )
    best = data.get("best_oa_location") or {}
    return {
        "doi": doi,
        "is_oa": bool(data.get("is_oa")),
        "pdf_url": best.get("url_for_pdf") or best.get("url"),
        "landing_url": best.get("url"),
        "title": data.get("title"),
    }
