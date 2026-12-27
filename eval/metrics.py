"""Metric functions for agent evaluation.

Pure functions (no LLM, no network) so they're unit-testable and fast. Faithfulness,
which needs a judge, is layered on top in harness.py.
"""
from __future__ import annotations


def _norm(items: list[str]) -> set[str]:
    return {i.strip().lower() for i in items if i}


def jaccard(a: list[str], b: list[str]) -> float:
    sa, sb = _norm(a), _norm(b)
    if not sa and not sb:
        return 1.0
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def task_success(result: dict, expected: dict) -> bool:
    """A case passes if target occupations overlap AND all must-include skills appear."""
    got_targets = _norm(result.get("target_occupations", []))
    want_targets = _norm(expected.get("target_occupations", []))
    targets_ok = bool(got_targets & want_targets) if want_targets else True

    produced_skills = _norm(
        [g.get("skill", "") for g in result.get("skill_gaps", [])]
        + result.get("target_occupations", [])
    )
    must = _norm(expected.get("must_include_skills", []))
    skills_ok = must.issubset(produced_skills) if must else True
    return targets_ok and skills_ok


def tool_call_accuracy(actual: list[str], expected: list[str]) -> float:
    return jaccard(actual, expected)


def aggregate(rows: list[dict]) -> dict:
    """Aggregate per-case rows into summary KPIs."""
    n = len(rows) or 1
    succ = sum(1 for r in rows if r.get("success")) / n
    tool_acc = sum(r.get("tool_accuracy", 0.0) for r in rows) / n
    guard = sum(1 for r in rows if r.get("guardrails_passed")) / n
    lat = sorted(r.get("latency_s", 0.0) for r in rows)
    cost = sum(r.get("cost_usd", 0.0) for r in rows)

    def pct(p: float) -> float:
        if not lat:
            return 0.0
        return round(lat[min(len(lat) - 1, int(p * len(lat)))], 4)

    return {
        "n_cases": len(rows),
        "task_success_rate": round(succ, 4),
        "tool_call_accuracy": round(tool_acc, 4),
        "guardrail_pass_rate": round(guard, 4),
        "latency_p50_s": pct(0.5),
        "latency_p95_s": pct(0.95),
        "total_cost_usd": round(cost, 6),
    }
