"""In-process vector index over stored multilingual chunk embeddings."""

from __future__ import annotations

import numpy as np

from packages.polyglot.retrieval.embeddings import cosine


class VectorIndex:
    def __init__(self) -> None:
        self.ids: list[str] = []
        self.matrix: np.ndarray | None = None
        self.original_matrix: np.ndarray | None = None

    def build(self, rows: list[tuple[str, list[float], list[float]]]) -> None:
        self.ids = [row[0] for row in rows]
        if not rows:
            self.matrix = None
            self.original_matrix = None
            return
        dim = max((len(row[1]) for row in rows), default=0)
        original_dim = max((len(row[2]) for row in rows), default=dim)
        self.matrix = np.zeros((len(rows), dim), dtype=float)
        self.original_matrix = np.zeros((len(rows), original_dim or dim), dtype=float)
        for idx, (_chunk_id, embedding, original) in enumerate(rows):
            if embedding:
                self.matrix[idx, : len(embedding)] = np.array(embedding[:dim], dtype=float)
            source = original or embedding
            if source:
                self.original_matrix[idx, : len(source)] = np.array(source[: self.original_matrix.shape[1]], dtype=float)

    def score(self, query_vec: list[float], original_query_vec: list[float] | None = None) -> dict[str, tuple[float, float]]:
        scores: dict[str, tuple[float, float]] = {}
        if self.matrix is None:
            return scores
        query = np.array(query_vec, dtype=float)
        original_query = np.array(original_query_vec or query_vec, dtype=float)
        for idx, chunk_id in enumerate(self.ids):
            english = cosine(query.tolist(), self.matrix[idx].tolist())
            original = cosine(original_query.tolist(), (self.original_matrix[idx] if self.original_matrix is not None else self.matrix[idx]).tolist())
            scores[chunk_id] = (english, original)
        return scores
