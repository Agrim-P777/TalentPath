"""Job-match agent: rank internal openings against the target profile.

Scores a synthetic openings dataset (data/openings.jsonl) by occupation match and overlap
with the target-role required skills, and returns ranked matches with a rationale.
"""
from __future__ import annotations

import json
from pathlib import Path

from .state import AgentState

PROJECT_ROOT = Path(__file__).resolve().parents[3]
OPENINGS_PATH = PROJECT_ROOT / "data" / "openings.jsonl"


def _load_openings() -> list[dict]:
    if not OPENINGS_PATH.exists():
        return []
    return [json.loads(line) for line in OPENINGS_PATH.read_text().splitlines() if line.strip()]


def match(state: AgentState) -> dict:
    targets = {t.get("label", "").lower() for t in state.get("target_occupations", [])}
    required = {s.get("label", "").lower() for s in state.get("required_skills", [])}

    matched: list[dict] = []
    for o in _load_openings():
        occ = o.get("occupation", "").lower()
        o_skills = {s.lower() for s in o.get("skills", [])}
        occ_hit = 1.0 if occ in targets else 0.0
        skill_overlap = len(required & o_skills) / max(1, len(o_skills))
        score = round(0.6 * occ_hit + 0.4 * skill_overlap, 3)
        if score > 0:
            matched.append({
                "title": o.get("title", o.get("occupation", "role")),
                "match_score": min(1.0, score),
                "rationale": (
                    f"Aligns with target role '{o.get('occupation')}'; "
                    f"covers {len(required & o_skills)} of the required skills."
                ),
            })

    matched.sort(key=lambda m: m["match_score"], reverse=True)
    matched = matched[:5]

    return {
        "matched_openings": matched,
        "tool_calls": ["jobmatch_agent"],
        "trace": [{"node": "jobmatch_agent", "matched": len(matched)}],
    }
