from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from packages.polyglot.artifacts.paths import paper_paths


def test_mathpix_contract(tmp_path: Path):
    paper_dir = tmp_path / "demo"
    paper_dir.mkdir()
    pdf = paper_dir / "demo.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    paths = paper_paths(paper_dir, pdf)
    paper_dir = paper_dir.resolve()
    assert paths.mathpix_md == paper_dir / "metadata" / "demo" / "mathpix" / "demo.md"
    assert paths.references_json == paper_dir / "metadata" / "paper" / "references.json"
    assert paths.english_md == paper_dir / "metadata" / "paper" / "english.md"
