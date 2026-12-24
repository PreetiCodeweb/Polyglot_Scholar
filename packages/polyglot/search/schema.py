"""Shared scholarly hit schema."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class PaperHit:
    title: str
    source: str
    authors: list[str] = field(default_factory=list)
    year: str | None = None
    abstract: str = ""
    doi: str | None = None
    arxiv_id: str | None = None
    url: str | None = None
    pdf_url: str | None = None
    venue: str | None = None
    cited_by: int | None = None
    oa_status: str | None = None
    language: str | None = None
    scraped_text: str = ""

    def key(self) -> str:
        if self.doi:
            return f"doi:{self.doi.lower()}"
        if self.arxiv_id:
            return f"arxiv:{self.arxiv_id.lower()}"
        return f"title:{self.title.strip().lower()}"

    def to_dict(self) -> dict:
        return asdict(self)
