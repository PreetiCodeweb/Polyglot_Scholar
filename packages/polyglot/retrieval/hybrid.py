"""Hybrid keyword + vector retrieval over English copies, with original-query matching and rerank."""

from __future__ import annotations

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from packages.polyglot.models import Chunk, Paper
from packages.polyglot.retrieval.chunking import chunk_paper
from packages.polyglot.retrieval.embeddings import cosine, embed_query, embed_texts, embedding_backend
from packages.polyglot.retrieval.index import VectorIndex


def index_chunks(session: Session, paper: Paper) -> int:
    session.query(Chunk).filter(Chunk.paper_id == paper.id).delete()
    raw_chunks = chunk_paper(
        paper.paper_dir,
        language=paper.language or "en",
        title=paper.english_title or paper.title,
    )
    vectors = embed_texts([c["text_en"] for c in raw_chunks]) if raw_chunks else []
    original_vectors = embed_texts([c["text_original"] for c in raw_chunks]) if raw_chunks else []
    for raw, vector, original_vector in zip(raw_chunks, vectors, original_vectors):
        session.add(
            Chunk(
                id=raw["id"],
                paper_id=paper.id,
                paper_title=raw.get("paper_title") or paper.title,
                language=raw.get("language") or paper.language or "en",
                section=raw["section"],
                ordinal=raw["ordinal"],
                text_original=raw["text_original"],
                text_en=raw["text_en"],
                embedding=vector,
                embedding_original=original_vector,
                token_count=raw["token_count"],
            )
        )
    paper.status = "indexed"
    session.commit()
    return len(raw_chunks)


def _rerank(query: str, items: list[dict]) -> list[dict]:
    query_tokens = {token for token in query.lower().split() if len(token) > 2}
    for item in items:
        text = f"{item.get('text_en', '')} {item.get('section', '')}".lower()
        overlap = len(query_tokens & set(text.split())) / max(len(query_tokens), 1)
        item["rerank_score"] = round(0.7 * item["score"] + 0.3 * overlap, 4)
    items.sort(key=lambda row: row["rerank_score"], reverse=True)
    return items


def hybrid_search(
    session: Session,
    query: str,
    paper_ids: list[str] | None = None,
    limit: int = 8,
    original_query: str | None = None,
) -> list[dict]:
    q = session.query(Chunk, Paper).join(Paper, Chunk.paper_id == Paper.id)
    if paper_ids:
        q = q.filter(Chunk.paper_id.in_(paper_ids))
    rows = q.all()
    if not rows:
        return []

    texts = [chunk.text_en for chunk, _paper in rows]
    original_texts = [chunk.text_original for chunk, _paper in rows]
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=4096)
    try:
        matrix = vectorizer.fit_transform(texts + [query])
        keyword_scores = cosine_similarity(matrix[-1], matrix[:-1]).ravel()
    except ValueError:
        keyword_scores = [0.0] * len(texts)

    query_vec = embed_query(query, corpus=texts)
    original_query_vec = embed_query(original_query or query, corpus=original_texts)
    index = VectorIndex()
    index.build(
        [
            (chunk.id, chunk.embedding or [], chunk.embedding_original or chunk.embedding or [])
            for chunk, _paper in rows
        ]
    )
    indexed_scores = index.score(query_vec, original_query_vec)
    scored = []
    for idx, (chunk, paper) in enumerate(rows):
        vector_score, original_score = indexed_scores.get(
            chunk.id,
            (
                cosine(query_vec, chunk.embedding or []),
                cosine(original_query_vec, chunk.embedding_original or chunk.embedding or []),
            ),
        )
        keyword = float(keyword_scores[idx])
        score = 0.45 * vector_score + 0.35 * keyword + 0.20 * original_score
        scored.append(
            {
                "chunk_id": chunk.id,
                "paper_id": paper.id,
                "paper_title": chunk.paper_title or paper.english_title or paper.title,
                "original_title": paper.original_title or paper.title,
                "section": chunk.section,
                "text_en": chunk.text_en,
                "text_original": chunk.text_original,
                "language": chunk.language or paper.language,
                "year": paper.year,
                "score": round(score, 4),
                "vector_score": round(vector_score, 4),
                "keyword_score": round(keyword, 4),
                "original_score": round(original_score, 4),
                "embedding_backend": embedding_backend(),
            }
        )
    scored.sort(key=lambda item: item["score"], reverse=True)
    return _rerank(query, scored[: max(limit * 2, limit)])[:limit]
