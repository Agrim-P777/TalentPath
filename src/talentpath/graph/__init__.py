"""ESCO knowledge-graph access."""
from __future__ import annotations


def get_graph():
    """Return the active graph backend per settings.graph_backend.

    Default 'local' = in-memory LocalGraph over the bundled ESCO sample (zero setup).
    Set TALENTPATH_GRAPH=neo4j to use a running Neo4j instance.
    """
    from ..config import settings

    if settings.graph_backend == "neo4j":
        from .neo4j_client import Neo4jClient

        return Neo4jClient()
    from .local_graph import LocalGraph

    return LocalGraph()
