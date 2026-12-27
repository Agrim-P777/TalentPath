"""RAG pipeline: ingest, retrieve, ground."""
from __future__ import annotations


def get_retriever():
    """Return the active retriever per settings.retriever_backend.

    Default 'local' = token-overlap LocalRetriever over the bundled corpus (zero setup).
    Set TALENTPATH_RETRIEVER=chroma to use the embedding/vector-store Retriever.
    """
    from ..config import settings

    if settings.retriever_backend == "chroma":
        from .retriever import Retriever

        return Retriever()
    from .local_retriever import LocalRetriever

    return LocalRetriever()
