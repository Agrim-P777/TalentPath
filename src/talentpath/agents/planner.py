"""Planner agent: decide which tools/agents the request actually needs.

The plan drives conditional routing in the orchestrator — e.g. a "only list the skill
gaps" request skips retrieval and job-matching; a "which internal roles could I move
into" request adds the job-match agent. Deterministic and rule-based for now; the LLM
seam (`get_llm`) is wired so this can become model-driven without changing callers.
"""
from __future__ import annotations

from pathlib import Path

from ..llm import get_llm
from .state import AgentState

_PROMPT = Path(__file__).parent.parent / "prompts" / "planner.md"


def plan(state: AgentState) -> dict:
    req = (state.get("request") or "").lower()
    _ = get_llm()  # exercise the LLM seam (mock offline); model-driven planning = Phase 4

    only_gaps = ("only" in req) and ("gap" in req)

    steps = ["graph_agent"]
    if not only_gaps:
        steps.append("rag_agent")          # retrieval/grounding unless a bare gap list
    steps.append("skillgap_agent")

    wants_roles = any(k in req for k in ("role", "opening", "internal", "position", "vacanc"))
    wants_move = any(k in req for k in ("move", "which", "could", "transition"))
    if (not only_gaps) and wants_roles and wants_move:
        steps.append("jobmatch_agent")     # rank internal openings only when asked

    return {
        "plan": steps,
        "retries": 0,
        "tool_calls": ["planner"],
        "trace": [{"node": "planner", "plan": steps}],
    }
