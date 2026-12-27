"""Central configuration, loaded from environment (.env)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    # Run modes (offline-first defaults — everything runs with no external services)
    llm_mode: str = os.getenv("TALENTPATH_LLM", "mock")          # mock | anthropic
    graph_backend: str = os.getenv("TALENTPATH_GRAPH", "local")  # local | neo4j
    retriever_backend: str = os.getenv("TALENTPATH_RETRIEVER", "local")  # local | chroma

    # LLM
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    model: str = os.getenv("TALENTPATH_MODEL", "claude-sonnet-5-5")
    max_tokens: int = int(os.getenv("TALENTPATH_MAX_TOKENS", "4096"))

    # Neo4j
    neo4j_uri: str = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    neo4j_user: str = os.getenv("NEO4J_USER", "neo4j")
    neo4j_password: str = os.getenv("NEO4J_PASSWORD", "")

    # Vector store
    chroma_path: str = os.getenv("CHROMA_PATH", "data/chroma")
    embedding_model: str = os.getenv(
        "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
    )

    # Observability
    trace_dir: str = os.getenv("TALENTPATH_TRACE_DIR", "traces")

    # Long-term memory store (profiles + prior recommendations)
    profiles_path: str = os.getenv("TALENTPATH_PROFILES", "data/profiles.json")

    # Per-agent context budget (tokens of injected context)
    context_budget: int = int(os.getenv("TALENTPATH_CONTEXT_BUDGET", "2500"))

    # Bounded retries for validator handoff
    max_retries: int = int(os.getenv("TALENTPATH_MAX_RETRIES", "2"))


settings = Settings()
