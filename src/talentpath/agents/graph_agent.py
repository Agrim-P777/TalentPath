"""Graph agent: ground the request in the occupation/skills knowledge graph.

Resolves the employee's current occupation, proposes target occupations, and returns the
union of required skills for those targets (what the employee needs to grow into them).
Backend is pluggable (local sample graph by default; Neo4j optional) via `get_graph()`.
"""
from __future__ import annotations

from ..graph import get_graph
from .state import AgentState


def ground(state: AgentState) -> dict:
    g = get_graph()
    employee = state.get("employee", {})
    occupation = employee.get("occupation", "")

    occ = g.resolve_occupation(occupation)
    targets = g.related_occupations(occ)
    target_labels = [t.get("label", "") for t in targets]
    required = g.required_skills(target_labels)

    return {
        "occupation_uri": occ,
        "target_occupations": targets,
        "required_skills": required,
        "tool_calls": ["graph_agent"],
        "trace": [{
            "node": "graph_agent",
            "occupation": occupation,
            "targets": target_labels,
            "required_skills": len(required),
        }],
    }
