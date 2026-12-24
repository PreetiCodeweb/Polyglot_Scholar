"""Subprocess wrappers for PDF ingest tools."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from .paths import REPO_ROOT, TOOLS_DIR, PaperPaths, paper_paths


class ToolError(RuntimeError):
    def __init__(self, tool: str, returncode: int, stdout: str, stderr: str):
        self.tool = tool
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        super().__init__(f"{tool} failed ({returncode}): {stderr or stdout}")


def _run(script: str, args: list[str], timeout: int = 700) -> dict[str, Any]:
    cmd = [sys.executable, str(TOOLS_DIR / script), *args]
    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=timeout,
        env=os.environ.copy(),
    )
    result = {
        "tool": script,
        "command": cmd,
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }
    if proc.returncode != 0:
        raise ToolError(script, proc.returncode, proc.stdout, proc.stderr)
    return result


def parse_pdf(pdf: str | Path, parser: str = "auto") -> dict[str, Any]:
    pdf_path = Path(pdf).expanduser().resolve()
    paths = paper_paths(pdf_path.parent, pdf_path)
    mathpix_ready = bool(os.environ.get("MATHPIX_APP_ID") and os.environ.get("MATHPIX_APP_KEY"))
    mineru_ready = bool(os.environ.get("MINERU_API_TOKEN"))

    if parser == "mathpix" or (parser == "auto" and mathpix_ready):
        return _run("api_mathpix.py", [str(pdf_path)])
    if parser == "mineru" or (parser == "auto" and mineru_ready):
        return _run(
            "api_mineru.py",
            ["-p", str(pdf_path), "-o", str(paths.metadata), "--ocr"],
        )
    raise ToolError(
        "parse_pdf",
        2,
        "",
        "No parser credentials available. Set MATHPIX_APP_ID/MATHPIX_APP_KEY or MINERU_API_TOKEN.",
    )


def render_pages(pdf: str | Path, output_dir: str | Path | None = None, dpi: int = 200) -> dict[str, Any]:
    args = [str(Path(pdf).expanduser().resolve()), "--dpi", str(dpi)]
    if output_dir:
        args.extend(["--output-dir", str(output_dir)])
    return _run("pdf_render.py", args)


def organize_paper(pdf: str | Path, force: bool = False) -> dict[str, Any]:
    args = ["--paper-file", str(Path(pdf).expanduser().resolve()), "--json"]
    if force:
        args.append("--force")
    return _run("organize_paper.py", args)


def prepare_paper_local_contract(paths: PaperPaths) -> None:
    """Ensure expected paper directories exist."""
    paths.mathpix_dir.mkdir(parents=True, exist_ok=True)
    paths.page_dir.mkdir(parents=True, exist_ok=True)
    paths.paper_meta_dir.mkdir(parents=True, exist_ok=True)
