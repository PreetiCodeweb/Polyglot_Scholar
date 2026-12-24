"""Local PDF-to-markdown fallback when Mathpix/MinerU keys are absent."""

from __future__ import annotations

from pathlib import Path


def parse_pdf_locally(pdf_path: Path, output_md: Path) -> str:
    output_md.parent.mkdir(parents=True, exist_ok=True)
    text = ""
    try:
        import pymupdf4llm

        text = pymupdf4llm.to_markdown(str(pdf_path))
    except Exception:
        import pymupdf

        doc = pymupdf.open(str(pdf_path))
        try:
            pages = []
            for index, page in enumerate(doc, start=1):
                pages.append(f"# Page {index}\n\n{page.get_text('text')}")
            text = "\n\n".join(pages)
        finally:
            doc.close()
    output_md.write_text(text or "", encoding="utf-8")
    return text
