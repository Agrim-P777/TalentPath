"""RAG agent: retrieve supporting HR context for the target roles.

Backend is pluggable (local token-overlap retriever by default; Chroma optional) via
`get_retriever()`. Hits carry a `source` so the validator can check that the result is
grounded in retrieved evidence.
"""
from __future__ import annotations

from ..rag import get_retriever
from .state import AgentState


def retrieve(state: AgentState) -> dict:
    retriever = get_retriever()
    query = state.get("request", "")
    targets = [t.get("label", "") for t in state.get("target_occupations", [])]
    hits = retriever.search(query, filters={"roles": targets})

    return {
        "retrieved": hits,
        "grounded_claims": [],  # claim-level faithfulness check: Phase 2
        "tool_calls": ["rag_agent"],
        "trace": [{"node": "rag_agent", "hits": len(hits)}],
    }
