from pathlib import Path
import sys
import tempfile
import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from packages.polyglot.migrate import apply_migrations  # noqa: E402
from packages.polyglot.models import Paper, PaperFile  # noqa: E402
from packages.polyglot import storage  # noqa: E402


class PaperStorageTests(unittest.TestCase):
    def test_persist_pdf_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            paper_dir = Path(tmp) / "demo-1"
            paper_dir.mkdir()
            pdf = paper_dir / "demo.pdf"
            pdf.write_bytes(b"%PDF-1.4 demo")
            engine = create_engine(f"sqlite:///{Path(tmp) / 'test.db'}", future=True)
            apply_migrations(engine)
            Session = sessionmaker(bind=engine, future=True)
            session = Session()
            paper = Paper(
                id="demo-1",
                title="Demo",
                paper_dir=str(paper_dir),
                pdf_path=str(pdf),
            )
            session.add(paper)
            session.commit()
            storage.persist_paper_pdf(session, paper)
            stored = session.get(PaperFile, "demo-1")
            self.assertIsNotNone(stored)
            self.assertEqual(stored.pdf_bytes, b"%PDF-1.4 demo")
            self.assertEqual(stored.filename, "demo.pdf")
            session.close()

    def test_restore_rewrites_missing_pdf(self):
        with tempfile.TemporaryDirectory() as tmp:
            papers_dir = Path(tmp) / "papers"
            papers_dir.mkdir()
            engine = create_engine(f"sqlite:///{Path(tmp) / 'test.db'}", future=True)
            apply_migrations(engine)
            Session = sessionmaker(bind=engine, future=True)
            session = Session()
            paper = Paper(
                id="demo-1",
                title="Demo",
                paper_dir=str(papers_dir / "demo-1"),
                pdf_path=str(papers_dir / "demo-1" / "demo.pdf"),
            )
            session.add(paper)
            session.add(
                PaperFile(paper_id="demo-1", filename="demo.pdf", pdf_bytes=b"%PDF-1.4 restored")
            )
            session.commit()
            session.close()

            original_dir = storage.PAPERS_DIR
            original_session = storage.SessionLocal
            storage.PAPERS_DIR = papers_dir
            storage.SessionLocal = Session
            try:
                restored = storage.restore_library_files()
            finally:
                storage.PAPERS_DIR = original_dir
                storage.SessionLocal = original_session

            target = papers_dir / "demo-1" / "demo.pdf"
            self.assertEqual(restored, 1)
            self.assertEqual(target.read_bytes(), b"%PDF-1.4 restored")
            session = Session()
            paper = session.get(Paper, "demo-1")
            self.assertEqual(paper.pdf_path, str(target))
            session.close()
