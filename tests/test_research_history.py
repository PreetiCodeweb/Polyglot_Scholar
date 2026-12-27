from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from packages.polyglot.orchestrator import conversation_has_answer  # noqa: E402
from packages.polyglot.synthesis.engine import _extractive_answer  # noqa: E402
from packages.polyglot.translation.detect import detect_language  # noqa: E402
from packages.polyglot.translation.service import translate_text  # noqa: E402


class DetectLanguageTests(unittest.TestCase):
    def test_english_query(self):
        self.assertEqual(detect_language("What is llm architecture")["language"], "en")

    def test_spanish_query(self):
        self.assertEqual(detect_language("¿Qué es la arquitectura de un LLM?")["language"], "es")

    def test_hindi_devanagari_query(self):
        self.assertEqual(detect_language("एलएलएम आर्किटेक्चर क्या होता है")["language"], "hi")

    def test_roman_hindi_query(self):
        detected = detect_language("LLM ka architecture kya hota h")
        self.assertEqual(detected["language"], "hi")

    def test_bengali_query(self):
        self.assertEqual(detect_language("এলএলএম আর্কিটেকচার কী")["language"], "bn")

    def test_roman_hindi_translates_to_english(self):
        result = translate_text("LLM ka architecture kya hota h", "hi", "en")
        self.assertNotEqual(result["text"].strip().lower(), "llm ka architecture kya hota h")
        self.assertIn("architecture", result["text"].lower())


class AnswerAndHistoryTests(unittest.TestCase):
    def test_extractive_answer_without_hits_still_returns_text(self):
        answer, citations = _extractive_answer("What is llm architecture", [], "answer", [])
        self.assertIn("No matching passages", answer)
        self.assertEqual(citations, [])

    def test_history_requires_assistant_text(self):
        class Msg:
            def __init__(self, role, content):
                self.role = role
                self.content = content

        self.assertFalse(conversation_has_answer([Msg("user", "What is llm architecture")]))
        self.assertTrue(
            conversation_has_answer(
                [Msg("user", "What is llm architecture"), Msg("assistant", "Literature brief grounded in the retrieved papers.")]
            )
        )


if __name__ == "__main__":
    unittest.main()
