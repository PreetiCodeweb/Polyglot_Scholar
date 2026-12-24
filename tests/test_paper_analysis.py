from pathlib import Path
import json
import sys
import tempfile
import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from packages.polyglot.ingest.analysis import (  # noqa: E402
    AnalysisLoadError,
    load_reference_file,
    load_section_files,
    persist_paper_analysis,
)
from packages.polyglot.migrate import apply_migrations, current_revision  # noqa: E402
from packages.polyglot.models import Paper, PaperReference, PaperSection  # noqa: E402


def _write_paper_tree(paper_dir: Path) -> None:
    pdf = paper_dir / "demo.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    sections = paper_dir / "metadata" / "paper" / "sections"
    sections.mkdir(parents=True)
    (sections / "01-abstract.md").write_text("# Abstract\n\nHello.\n", encoding="utf-8")
    (sections / "02-methods.md").write_text("# Methods\n\nWorld.\n", encoding="utf-8")
    refs = [
        {"id": "ref-001", "year": "2024", "raw_text": "[1] Example. 2024."},
        {"id": "ref-002", "year": "2023", "raw_text": "[2] Other. 2023."},
    ]
    (paper_dir / "metadata" / "paper" / "references.json").write_text(
        json.dumps(refs), encoding="utf-8"
    )


class PaperAnalysisTests(unittest.TestCase):
    def test_load_and_replace_without_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            paper_dir = Path(tmp) / "demo"
            paper_dir.mkdir()
            _write_paper_tree(paper_dir)
            self.assertEqual(len(load_section_files(paper_dir)), 2)
            self.assertEqual(len(load_reference_file(paper_dir)), 2)

            engine = create_engine(f"sqlite:///{Path(tmp) / 'test.db'}", future=True)
            apply_migrations(engine)
            self.assertEqual(current_revision(engine), 4)
            Session = sessionmaker(bind=engine, future=True)
            session = Session()
            paper = Paper(
                id="demo-1",
                title="Demo",
                paper_dir=str(paper_dir),
                pdf_path=str(paper_dir / "demo.pdf"),
            )
            session.add(paper)
            session.commit()

            persist_paper_analysis(session, paper)
            persist_paper_analysis(session, paper)
            self.assertEqual(session.query(PaperSection).filter_by(paper_id="demo-1").count(), 2)
            self.assertEqual(session.query(PaperReference).filter_by(paper_id="demo-1").count(), 2)
            session.close()

    def test_invalid_references_are_not_silently_dropped(self):
        with tempfile.TemporaryDirectory() as tmp:
            paper_dir = Path(tmp) / "demo"
            paper_dir.mkdir()
            _write_paper_tree(paper_dir)
            (paper_dir / "metadata" / "paper" / "references.json").write_text("{bad", encoding="utf-8")
            with self.assertRaises(AnalysisLoadError):
                load_reference_file(paper_dir)


if __name__ == "__main__":
    unittest.main()
