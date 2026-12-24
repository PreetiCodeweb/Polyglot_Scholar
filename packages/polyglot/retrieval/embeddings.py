"""Embedding backend: multilingual sentence-transformers, otherwise TF-IDF vectors."""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from packages.polyglot.config import EMBEDDING_MODEL

_VECTORIZER: TfidfVectorizer | None = None
_BACKEND = "tfidf"


@lru_cache(maxsize=1)
def _st_model():
    global _BACKEND
    try:
        from sentence_transformers import SentenceTransformer

        model = SentenceTransformer(EMBEDDING_MODEL)
        _BACKEND = "multilingual-minilm"
        return model
    except Exception:
        _BACKEND = "tfidf"
        return None


def embedding_backend() -> str:
    _st_model()
    return _BACKEND


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    model = _st_model()
    if model is not None:
        vectors = model.encode(texts, normalize_embeddings=True)
        return [vec.astype(float).tolist() for vec in vectors]

    global _VECTORIZER
    _VECTORIZER = TfidfVectorizer(max_features=768, ngram_range=(1, 2))
    matrix = _VECTORIZER.fit_transform(texts)
    dense = normalize(matrix).toarray()
    return [row.astype(float).tolist() for row in dense]


def embed_query(text: str, corpus: list[str] | None = None) -> list[float]:
    model = _st_model()
    if model is not None:
        vector = model.encode([text], normalize_embeddings=True)[0]
        return vector.astype(float).tolist()
    if _VECTORIZER is None:
        embed_texts(corpus or [text])
    assert _VECTORIZER is not None
    matrix = normalize(_VECTORIZER.transform([text])).toarray()[0]
    return matrix.astype(float).tolist()


def cosine(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return 0.0
    va = np.array(a, dtype=float)
    vb = np.array(b, dtype=float)
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    if denom == 0:
        return 0.0
    n = min(len(va), len(vb))
    return float(np.dot(va[:n], vb[:n]) / denom)
