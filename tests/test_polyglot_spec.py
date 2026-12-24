from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from packages.polyglot.retrieval.chunking import chunk_paper  # noqa: E402
from packages.polyglot.synthesis.engine import classify_intent, comparison_table, plan_query  # noqa: E402
from packages.polyglot.synthesis.verify import verify_claims  # noqa: E402
from packages.polyglot.translation.service import _protect, _restore, translate_paper, translate_text  # noqa: E402
from packages.polyglot.reports.export import _brief_payload, _lines  # noqa: E402


class TranslationSpecTests(unittest.TestCase):
    def test_protects_citations_numbers_and_equations(self):
        text = "See [12] and 0.81 with $x+y$ from Example 2024."
        protected, held = _protect(text)
        self.assertNotIn("[12]", protected)
        self.assertTrue(held)
        restored = _restore(protected, held)
        self.assertIn("[12]", restored)
        self.assertIn("0.81", restored)
        self.assertIn("$x+y$", restored)
        self.assertIn("XXHOLD", protected)

    def test_english_paper_skips_translation(self):
        result = translate_paper("# Abstract\n\nThis is an English paper.", "en")
        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["text"], "# Abstract\n\nThis is an English paper.")

    def test_identity_when_languages_match(self):
        result = translate_text("hola", "es", "es")
        self.assertEqual(result["engine"], "identity")


class RetrievalAndBriefTests(unittest.TestCase):
    def test_chunk_alignment_keeps_original_and_english(self):
        paper_dir = Path(self.id().replace(".", "_"))
        # Use a temp tree under /tmp via unittest is harder; write beside tests tmp.
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "paper.pdf").write_bytes(b"%PDF-1.4")
            meta = root / "metadata" / "paper"
            meta.mkdir(parents=True)
            (meta / "original.md").write_text("# Titulo\n\nTexto original uno.\n\n# Metodo\n\nDetalle original.", encoding="utf-8")
            (meta / "english.md").write_text("# Title\n\nEnglish text one.\n\n# Method\n\nOriginal detail translated.", encoding="utf-8")
            chunks = chunk_paper(root, language="es", title="Title")
            self.assertTrue(chunks)
            self.assertTrue(any("Texto original" in c["text_original"] or "Detalle original" in c["text_original"] for c in chunks))
            self.assertTrue(any("English text" in c["text_en"] or "translated" in c["text_en"] for c in chunks))
            self.assertEqual(chunks[0]["language"], "es")

    def test_planner_compare_and_gap(self):
        self.assertEqual(classify_intent("compare recent methods"), "compare")
        self.assertEqual(plan_query("find research gaps")["intent"], "gap")

    def test_verifier_flags_unsupported_and_checks_both_passages(self):
        hits = [
            {
                "paper_id": "p1",
                "section": "method",
                "text_en": "The verifier checks claims against retrieved passages.",
                "text_original": "El verificador revisa las afirmaciones.",
            }
        ]
        results = verify_claims(
            "The verifier checks claims against retrieved passages [1]. Unicorns invented the telescope in the year 1402 without any retrieved evidence.",
            hits,
        )
        statuses = {item["status"] for item in results}
        self.assertIn("unsupported", statuses)

    def test_report_includes_papers_and_languages(self):
        conversation = {
            "title": "Comparar metodos",
            "user_language": "es",
            "extra": {
                "intent": "compare",
                "papers_used": [{"title": "Demo", "original_title": "Demo", "language": "es", "translation_status": "complete"}],
                "comparison_table": [{"paper": "Demo", "original_language": "es", "year": "2024", "method": "m", "dataset": "d", "metric": "f1", "limitation": "l"}],
                "source_appendix": [{"original_title": "Demo", "english_title": "Demo", "language": "es", "link": "http://example", "oa_status": "open"}],
            },
            "messages": [
                {"role": "assistant", "content": "Resumen citado [1].", "citations": [{"id": 1, "paper_title": "Demo", "section": "m", "quote": "q"}], "extra": {}}
            ],
        }
        payload = _brief_payload(conversation)
        self.assertEqual(payload["language"], "es")
        lines = "\n".join(_lines(conversation))
        self.assertIn("Papers used", lines)
        self.assertIn("es", lines)
        self.assertIn("Comparison table", lines)
        table = comparison_table(payload["comparison_table"] and [{"paper": "Demo", "original_language": "es", "year": "2024", "method": "m", "dataset": "d", "metric": "f1", "limitation": "l", "original_title": "Demo", "english_title": "Demo"}])
        self.assertEqual(table[0]["original_language"], "es")


if __name__ == "__main__":
    unittest.main()
