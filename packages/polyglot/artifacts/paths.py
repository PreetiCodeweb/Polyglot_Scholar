"""Filesystem contracts for ingested papers."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
TOOLS_DIR = REPO_ROOT / "tools"
PAPERS_DIR = REPO_ROOT / "papers"


@dataclass(frozen=True)
class PaperPaths:
    paper_dir: Path
    pdf: Path
    stem: str

    @property
    def metadata(self) -> Path:
        return self.paper_dir / "metadata"

    @property
    def mathpix_dir(self) -> Path:
        return self.metadata / self.stem / "mathpix"

    @property
    def mathpix_md(self) -> Path:
        return self.mathpix_dir / f"{self.stem}.md"

    @property
    def mineru_auto_dir(self) -> Path:
        return self.metadata / self.stem / "auto"

    @property
    def mineru_md(self) -> Path:
        return self.mineru_auto_dir / f"{self.stem}.md"

    @property
    def page_dir(self) -> Path:
        return self.metadata / "page"

    @property
    def paper_meta_dir(self) -> Path:
        return self.metadata / "paper"

    @property
    def full_md(self) -> Path:
        return self.paper_meta_dir / "full.md"

    @property
    def references_json(self) -> Path:
        return self.paper_meta_dir / "references.json"

    @property
    def sections_dir(self) -> Path:
        return self.paper_meta_dir / "sections"

    @property
    def original_md(self) -> Path:
        return self.paper_meta_dir / "original.md"

    @property
    def english_md(self) -> Path:
        return self.paper_meta_dir / "english.md"

    @property
    def language_json(self) -> Path:
        return self.metadata / "language.json"


def paper_paths(paper_dir: str | Path, pdf: str | Path | None = None) -> PaperPaths:
    directory = Path(paper_dir).expanduser().resolve()
    if pdf is None:
        pdfs = sorted(directory.glob("*.pdf"))
        if not pdfs:
            raise FileNotFoundError(f"No PDF found in {directory}")
        pdf_path = pdfs[0]
    else:
        pdf_path = Path(pdf).expanduser().resolve()
    return PaperPaths(paper_dir=directory, pdf=pdf_path, stem=pdf_path.stem)
