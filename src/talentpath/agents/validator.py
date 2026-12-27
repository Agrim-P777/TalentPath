"""Validator agent: assemble the result and run guardrails; own retry/handoff."""
from __future__ import annotations

from ..config import settings
from ..guardrails.schemas import CareerPathResult
from ..guardrails.validators import run_guardrails
from .state import AgentState


def validate(state: AgentState) -> dict:
    """Assemble the structured result, validate it, and decide pass/retry.

    Returns a guardrail_report; the orchestrator's conditional edge reads it to either
    finish or hand control back (bounded by settings.max_retries).
    """
    draft = {
        "target_occupations": [t.get("label") for t in state.get("target_occupations", [])],
        "skill_gaps": state.get("skill_gaps", []),
        "matched_openings": state.get("matched_openings", []),
        "citations": [h.get("source") for h in state.get("retrieved", [])],
    }

    report = run_guardrails(
        draft=draft,
        schema=CareerPathResult,
        evidence=state.get("retrieved", []),
        employee=state.get("employee", {}),
    )

    # Long-term memory: what's new vs. prior recommendations for this employee.
    prior = state.get("prior_recommendations") or []
    memory_delta: dict = {}
    if prior:
        prev_targets = {
            str(t).lower() for rec in prior for t in rec.get("target_occupations", [])
        }
        cur_targets = [t.get("label") for t in state.get("target_occupations", [])]
        memory_delta = {
            "prior_runs": len(prior),
            "previously_recommended_targets": sorted(prev_targets),
            "new_targets_since_last": [t for t in cur_targets if str(t).lower() not in prev_targets],
        }

    retries = state.get("retries", 0)

    return {
        "result": draft,
        "guardrail_report": report,
        "memory_delta": memory_delta,
        "retries": retries + (0 if report["passed"] else 1),
        "tool_calls": ["validator"],
        "trace": [{"node": "validator", "passed": report["passed"], "retries": retries}],
    }
