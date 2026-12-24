"""Runtime configuration for Polyglot Scholar."""

from __future__ import annotations

import os
from pathlib import Path

from packages.polyglot.artifacts.paths import REPO_ROOT


def _load_dotenv() -> None:
    path = REPO_ROOT / ".env"
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


_load_dotenv()

DATA_DIR = Path(os.environ.get("POLYGLOT_DATA_DIR", REPO_ROOT / "data")).resolve()
UPLOAD_DIR = DATA_DIR / "uploads"
REPORT_DIR = DATA_DIR / "reports"
PAPERS_DIR = Path(os.environ.get("POLYGLOT_PAPERS_DIR", REPO_ROOT / "papers")).resolve()

def _normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


DATABASE_URL = _normalize_database_url(
    os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{DATA_DIR / 'polyglot.db'}",
    )
)
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

MAX_UPLOAD_BYTES = int(os.environ.get("MAX_UPLOAD_BYTES", 50 * 1024 * 1024))
ALLOWED_PDF_TYPES = {"application/pdf", "application/x-pdf"}

UNPAYWALL_EMAIL = os.environ.get("UNPAYWALL_EMAIL", "research@polyglot.local")
SEMANTIC_SCHOLAR_API_KEY = os.environ.get("SEMANTIC_SCHOLAR_API_KEY", "")
OPENALEX_MAILTO = os.environ.get("OPENALEX_MAILTO", UNPAYWALL_EMAIL)
LIBRETRANSLATE_URL = os.environ.get("LIBRETRANSLATE_URL", "")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

EMBEDDING_MODEL = os.environ.get(
    "EMBEDDING_MODEL",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
)
AUTO_IMPORT_LIMIT = int(os.environ.get("AUTO_IMPORT_LIMIT", "2"))
SEARCH_TIMEOUT_SECONDS = int(os.environ.get("SEARCH_TIMEOUT_SECONDS", "18"))
SCRAPE_USER_AGENT = os.environ.get(
    "SCRAPE_USER_AGENT",
    "PolyglotScholar/0.2 (research; +https://localhost)",
)
CORS_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080",
    ).split(",")
    if origin.strip()
]


def ensure_dirs() -> None:
    for path in (DATA_DIR, UPLOAD_DIR, REPORT_DIR, PAPERS_DIR):
        path.mkdir(parents=True, exist_ok=True)
