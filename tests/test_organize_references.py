from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from organize_paper import extract_references_from_markdown  # noqa: E402


def test_list_style_references():
    md = """# Paper

## **References**

- [1] Example Author. A paper title. 2024.
- [2] Another Author. Another title. 2023.
"""
    refs = extract_references_from_markdown(md)
    assert len(refs) == 2
    assert refs[0]["id"] == "ref-001"
    assert refs[0]["year"] == "2024"
    assert "Example Author" in refs[0]["raw_text"]
