"""Retriever: vector search + optional re-ranking."""
from __future__ import annotations

from ..config import settings


class Retriever:
    def __init__(self, top_k: int = 8, rerank_k: int = 4):
        self.top_k = top_k
        self.rerank_k = rerank_k
        self._collection = None

    def _collection_or_open(self):
        if self._collection is None:
            import chromadb

            client = chromadb.PersistentClient(path=settings.chroma_path)
            self._collection = client.get_or_create_collection("hr_corpus")
        return self._collection

    def search(self, query: str, filters: dict | None = None) -> list[dict]:
        """Return re-ranked hits as [{text, source, score}].

        TODO:
          - Embed query (settings.embedding_model) + Chroma query(top_k).
          - Re-rank top_k -> rerank_k (cross-encoder or LLM re-rank).
          - Apply metadata filters (e.g. role tags) when present.
        """
        _ = (query, filters, self.top_k, self.rerank_k)
        return []  # TODO
