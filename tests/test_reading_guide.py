from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from packages.polyglot.guide import explain_passage, load_guide_map  # noqa: E402
from packages.polyglot.models import Paper  # noqa: E402


def _write_pdf(path: Path, lines: list[str]) -> None:
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page()
    y = 72
    for line in lines:
        page.insert_text((72, y), line, fontsize=12)
        y += 28
    doc.save(str(path))
    doc.close()


class ReadingGuideTests(unittest.TestCase):
    def _paper(self, root: Path, language: str = "es") -> Paper:
        pdf = root / "paper.pdf"
        _write_pdf(
            pdf,
            [
                "Revision automatica de articulos cientificos",
                "Resumen Este articulo compara metodos recientes.",
                "Metodo Proponemos un flujo que detecta el idioma.",
                "Limitaciones Una limitacion es que los PDF escaneados pierden ecuaciones.",
            ],
        )
        meta = root / "metadata" / "paper"
        meta.mkdir(parents=True)
        (meta / "original.md").write_text(
            "Revision automatica de articulos cientificos\n\n"
            "Resumen Este articulo compara metodos recientes.\n\n"
            "Metodo Proponemos un flujo que detecta el idioma.\n\n"
            "Limitaciones Una limitacion es que los PDF escaneados pierden ecuaciones.\n",
            encoding="utf-8",
        )
        (meta / "english.md").write_text(
            "Automatic review of scientific articles\n\n"
            "Abstract This article compares recent methods.\n\n"
            "Method We propose a flow that detects the language.\n\n"
            "Limitations One limitation is that scanned PDFs lose equations.\n",
            encoding="utf-8",
        )
        return Paper(
            id="guide-demo",
            title="Automatic review of scientific articles",
            original_title="Revision automatica de articulos cientificos",
            english_title="Automatic review of scientific articles",
            language=language,
            paper_dir=str(root),
            pdf_path=str(pdf),
            translation_status="complete",
        )

    def test_extracts_selectable_pdf_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            paper = self._paper(Path(tmp))
            mapping = load_guide_map(paper)
            blocks = mapping["pages"][0]["blocks"]
            self.assertTrue(mapping["has_text_layer"])
            self.assertGreaterEqual(len(blocks), 3)
            texts = " ".join(block["text"] for block in blocks)
            self.assertIn("Resumen", texts)
            self.assertTrue(all(block["bbox"] for block in blocks))

    def test_explains_limitations_and_returns_english(self):
        with tempfile.TemporaryDirectory() as tmp:
            paper = self._paper(Path(tmp))
            with patch(
                "packages.polyglot.guide.translate_text",
                return_value={
                    "text": "One limitation is that scanned PDFs lose equations.",
                    "engine": "test",
                    "source": "es",
                    "target": "en",
                    "status": "ok",
                },
            ):
                result = explain_passage(
                    paper,
                    "Limitaciones Una limitacion es que los PDF escaneados pierden ecuaciones.",
                )
            self.assertEqual(result["role"], "limitation")
            self.assertEqual(result["section"], "Limitations")
            self.assertIn("limitations", result["explanation"].lower())
            self.assertIn("scanned PDFs", result["english_text"])
            self.assertEqual(result["language"], "es")

    def test_english_paper_skips_translation_and_keeps_role(self):
        with tempfile.TemporaryDirectory() as tmp:
            paper = self._paper(Path(tmp), language="en")
            result = explain_passage(paper, "Abstract This article compares recent methods.")
            self.assertTrue(result["already_english"])
            self.assertEqual(result["english_text"], "Abstract This article compares recent methods.")
            self.assertEqual(result["role"], "abstract")
            self.assertEqual(result["translation_engine"], "identity")


if __name__ == "__main__":
    unittest.main()
