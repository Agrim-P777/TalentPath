"""Neo4j client for the ESCO graph.

Lazy driver so the skeleton imports without a running DB. Query methods return typed
dicts matching the shapes in agents/state.py.
"""
from __future__ import annotations

from ..config import settings


class Neo4jClient:
    def __init__(self):
        self._driver = None

    def _driver_or_connect(self):
        if self._driver is None:
            from neo4j import GraphDatabase

            self._driver = GraphDatabase.driver(
                settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password)
            )
        return self._driver

    def resolve_occupation(self, text: str) -> str:
        """Map free-text occupation to an ESCO occupation URI.

        TODO: full-text index + embedding fallback. Placeholder echoes the label.
        """
        return f"esco:occupation/{text.strip().lower().replace(' ', '-')}"

    def related_occupations(self, occupation: str) -> list[dict]:
        """Target occupations via ISCO hierarchy + shared essential skills.

        Cypher (Phase 1):
            MATCH (o:Occupation {label:$label})-[:ESSENTIAL_SKILL]->(s:Skill)
                  <-[:ESSENTIAL_SKILL]-(t:Occupation)
            WHERE t <> o
            RETURN t.label AS label, count(s) AS shared
            ORDER BY shared DESC LIMIT 5
        """
        return []  # TODO: run query

    def required_skills(self, occupations: list[str]) -> list[dict]:
        """Union of essential/optional skills across the given (target) occupations.

        Cypher:
            MATCH (o:Occupation)-[r:ESSENTIAL_SKILL|OPTIONAL_SKILL]->(s:Skill)
            WHERE o.label IN $labels
            RETURN DISTINCT s.label AS label, type(r)='ESSENTIAL_SKILL' AS essential
        """
        return []  # TODO: run query

    def close(self):
        if self._driver is not None:
            self._driver.close()
