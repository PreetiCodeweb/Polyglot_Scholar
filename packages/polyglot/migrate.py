"""Versioned schema migrations for SQLite and PostgreSQL.

`create_all()` is not used to evolve an existing database. Each revision is
applied once and recorded in `schema_migrations`.
"""

from __future__ import annotations

from sqlalchemy import Column, DateTime, Integer, MetaData, String, Table, inspect, text
from sqlalchemy.engine import Engine

from .models import (
    Chunk,
    Conversation,
    Job,
    Message,
    Paper,
    PaperFile,
    PaperReference,
    PaperSection,
    QueryRecord,
    Report,
    ScrapeLog,
    SearchCache,
    TranslationCache,
    User,
    utcnow,
)

BASELINE_TABLES = (
    Paper.__table__,
    Chunk.__table__,
    Job.__table__,
    Conversation.__table__,
    Message.__table__,
    Report.__table__,
    SearchCache.__table__,
)

ANALYSIS_TABLES = (
    PaperSection.__table__,
    PaperReference.__table__,
)

SPEC_TABLES = (
    User.__table__,
    QueryRecord.__table__,
    TranslationCache.__table__,
    ScrapeLog.__table__,
)

PAPER_COLUMNS = {
    "original_title": "VARCHAR(1024) DEFAULT ''",
    "english_title": "VARCHAR(1024) DEFAULT ''",
    "landing_url": "VARCHAR(1024)",
    "pdf_url": "VARCHAR(1024)",
    "oa_status": "VARCHAR(32) DEFAULT 'unknown'",
    "translation_status": "VARCHAR(32) DEFAULT 'pending'",
    "translation_engine": "VARCHAR(64) DEFAULT ''",
}

CHUNK_COLUMNS = {
    "paper_title": "VARCHAR(1024) DEFAULT ''",
    "language": "VARCHAR(16) DEFAULT 'en'",
    "embedding_original": "JSON",
}

CONVERSATION_COLUMNS = {
    "extra": "JSON",
}


def _migrations_table(metadata: MetaData) -> Table:
    return Table(
        "schema_migrations",
        metadata,
        Column("version", Integer, primary_key=True),
        Column("name", String(128), nullable=False),
        Column("applied_at", DateTime(timezone=True), nullable=False),
    )


def _applied_versions(engine: Engine) -> set[int]:
    inspector = inspect(engine)
    if "schema_migrations" not in inspector.get_table_names():
        return set()
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT version FROM schema_migrations")).fetchall()
    return {int(row[0]) for row in rows}


def _record(engine: Engine, version: int, name: str) -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO schema_migrations (version, name, applied_at) "
                "VALUES (:version, :name, :applied_at)"
            ),
            {"version": version, "name": name, "applied_at": utcnow()},
        )


def _create_tables(engine: Engine, tables: tuple) -> None:
    existing = set(inspect(engine).get_table_names())
    for table in tables:
        if table.name not in existing:
            table.create(bind=engine, checkfirst=False)


def _create_index(engine: Engine, name: str, table: str, columns: str) -> None:
    inspector = inspect(engine)
    existing = {idx["name"] for idx in inspector.get_indexes(table)}
    if name in existing:
        return
    with engine.begin() as conn:
        conn.execute(text(f"CREATE INDEX IF NOT EXISTS {name} ON {table} ({columns})"))


def _add_columns(engine: Engine, table: str, columns: dict[str, str]) -> None:
    inspector = inspect(engine)
    if table not in inspector.get_table_names():
        return
    existing = {col["name"] for col in inspector.get_columns(table)}
    with engine.begin() as conn:
        for name, ddl in columns.items():
            if name in existing:
                continue
            conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))


def _migration_001_baseline(engine: Engine) -> None:
    """Create the original Polyglot tables on a fresh database."""
    _create_tables(engine, BASELINE_TABLES)


def _migration_002_paper_analysis(engine: Engine) -> None:
    """Add paper_sections and paper_references with foreign keys and indexes."""
    _create_tables(engine, ANALYSIS_TABLES)


def _migration_003_query_indexes(engine: Engine) -> None:
    """Add missing foreign-key indexes used by paper and conversation lookups."""
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    if "chunks" in tables:
        _create_index(engine, "ix_chunks_paper_id", "chunks", "paper_id")
    if "messages" in tables:
        _create_index(engine, "ix_messages_conversation_id", "messages", "conversation_id")
    if "jobs" in tables:
        _create_index(engine, "ix_jobs_paper_id", "jobs", "paper_id")
        _create_index(engine, "ix_jobs_status", "jobs", "status")


def _migration_004_spec_storage(engine: Engine) -> None:
    """Add users, query records, translation cache, scrape logs, and paper metadata."""
    _create_tables(engine, SPEC_TABLES)
    # Fresh installs created Paper/Chunk/Conversation from current models in 001.
    # Existing installs need additive columns.
    if engine.dialect.name == "sqlite":
        paper_cols = {k: v.replace("JSON", "TEXT") for k, v in PAPER_COLUMNS.items()}
        chunk_cols = {k: v.replace("JSON", "TEXT") for k, v in CHUNK_COLUMNS.items()}
        convo_cols = {k: v.replace("JSON", "TEXT") for k, v in CONVERSATION_COLUMNS.items()}
    else:
        paper_cols = {k: v.replace("JSON", "JSONB") for k, v in PAPER_COLUMNS.items()}
        chunk_cols = {k: v.replace("JSON", "JSONB") for k, v in CHUNK_COLUMNS.items()}
        convo_cols = {k: v.replace("JSON", "JSONB") for k, v in CONVERSATION_COLUMNS.items()}
    _add_columns(engine, "papers", paper_cols)
    _add_columns(engine, "chunks", chunk_cols)
    _add_columns(engine, "conversations", convo_cols)
    _create_index(engine, "ix_translation_cache_key", "translation_cache", "cache_key")
    _create_index(engine, "ix_queries_conversation_id", "queries", "conversation_id")
    _create_index(engine, "ix_search_cache_query", "search_cache", "query")


def _migration_005_paper_files(engine: Engine) -> None:
    """Store paper PDFs in the database so hosts with ephemeral disks can restore them."""
    _create_tables(engine, (PaperFile.__table__,))


MIGRATIONS = (
    (1, "baseline_original_tables", _migration_001_baseline),
    (2, "paper_sections_and_references", _migration_002_paper_analysis),
    (3, "query_indexes", _migration_003_query_indexes),
    (4, "spec_storage_and_translation", _migration_004_spec_storage),
    (5, "paper_files", _migration_005_paper_files),
)


def apply_migrations(engine: Engine) -> list[str]:
    metadata = MetaData()
    table = _migrations_table(metadata)
    table.create(bind=engine, checkfirst=True)

    applied = _applied_versions(engine)
    ran: list[str] = []
    for version, name, fn in MIGRATIONS:
        if version in applied:
            continue
        fn(engine)
        _record(engine, version, name)
        ran.append(f"{version}:{name}")
    return ran


def current_revision(engine: Engine) -> int:
    versions = _applied_versions(engine)
    return max(versions) if versions else 0
