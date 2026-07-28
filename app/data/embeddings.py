"""
Liczenie embeddingów (wektorów) tekstu modelem sentence-transformers.

Model ładujemy leniwie (dopiero przy pierwszym `embed_texts`), a nie przy imporcie
modułu - import nie powinien pobierać ~90MB wag z internetu ani ich wczytywać do
pamięci, jeśli akurat nie liczymy żadnych embeddingów (np. w testach, gdzie
`embed_texts` jest mockowane).
"""
from functools import lru_cache

from sentence_transformers import SentenceTransformer

from app.config import settings


@lru_cache(maxsize=1)
def _get_model() -> SentenceTransformer:
    return SentenceTransformer(settings.embedding_model_name)


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Zamienia listę tekstów na listę wektorów (embeddingów)."""
    return _get_model().encode(texts, show_progress_bar=False).tolist()
