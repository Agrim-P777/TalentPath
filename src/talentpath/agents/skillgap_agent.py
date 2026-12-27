"""Skill-gap agent: compute gaps between current and target-role required skills."""
from __future__ import annotations

from .state import AgentState


def compute_gaps(state: AgentState) -> dict:
    """Diff current skills against required skills for the target occupations.

    This node is intentionally mostly deterministic — the gap is a set operation over
    graph facts, not something to hallucinate. The LLM is used only to phrase the
    recommendation, not to invent the gaps.
    """
    current = {s.lower() for s in state.get("employee", {}).get("skills", [])}
    required = state.get("required_skills", [])

    gaps = []
    for req in required:
        label = req.get("label", "")
        if label.lower() not in current:
            gaps.append(
                {
                    "skill": label,
                    "essential": req.get("essential", True),
                    "proficiency_target": req.get("proficiency"),
                }
            )
    # Essential-first ordering.
    gaps.sort(key=lambda g: (not g["essential"], g["skill"]))

    return {
        "skill_gaps": gaps,
        "tool_calls": ["skillgap_agent"],
        "trace": [{"node": "skillgap_agent", "gaps": len(gaps)}],
    }
