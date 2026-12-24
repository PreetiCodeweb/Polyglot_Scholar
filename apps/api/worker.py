"""Background worker for ingest jobs."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from packages.polyglot.db import init_db
from packages.polyglot.jobs.queue import worker_loop

if __name__ == "__main__":
    init_db()
    worker_loop()
