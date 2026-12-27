"""Guardrail checks: schema, groundedness, PII, and fairness.

Fairness matters a lot here: this agent influences HR career decisions, so reasoning must
not hinge on protected attributes. These checks run on every output and are reported to
the validator, which decides pass / bounded-retry.
"""
from __future__ import annotations

import re
from typing import Any, Type

from pydantic import BaseModel, ValidationError

# Protected / sensitive attributes that must not drive recommendations.
# Matched on word boundaries (not substrings) so legitimate skills like "management"
# don't false-positive on "age". "pregnan" is a prefix (pregnant/pregnancy).
PROTECTED_TERMS = [
    "age", "gender", "sex", "race", "ethnicity", "religion",
    "disability", "marital", "national origin", "sexual orientation",
]
PROTECTED_PATTERNS = {t: re.compile(rf"\b{re.escape(t)}\b", re.I) for t in PROTECTED_TERMS}
PROTECTED_PATTERNS["pregnancy"] = re.compile(r"\bpregnan\w*", re.I)

# Lightweight PII patterns (extend for your locale).
PII_PATTERNS = {
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    "phone": re.compile(r"(?<!\d)(\+?\d[\d\s-]{8,}\d)(?!\d)"),
    "ssn_like": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
}


def check_schema(draft: dict, schema: Type[BaseModel]) -> dict:
    try:
        schema.model_validate(draft)
        return {"ok": True, "errors": []}
    except ValidationError as e:
        return {"ok": False, "errors": [str(err) for err in e.errors()]}


def check_pii(draft: dict) -> dict:
    blob = str(draft)
    found = {name: bool(p.search(blob)) for name, p in PII_PATTERNS.items()}
    hits = [k for k, v in found.items() if v]
    return {"ok": not hits, "found": hits}


def check_fairness(draft: dict, employee: dict) -> dict:
    """Flag any protected-attribute term surfacing in the recommendation (word-boundary
    match, so job skills containing a protected substring — e.g. 'management' — don't trip it)."""
    blob = str(draft)
    flagged = sorted(name for name, pat in PROTECTED_PATTERNS.items() if pat.search(blob))
    return {"ok": not flagged, "flagged": flagged}


def check_groundedness(draft: dict, evidence: list[dict]) -> dict:
    """Verify the result's claims against retrieved evidence (real, not just "has citations").

    Derives claims from the target occupations and skill gaps, then uses
    rag.grounding.verify to check how many are supported by a retrieved chunk. If no
    retrieval was performed (evidence empty — e.g. a bare "list the gaps" request), the
    check is not applicable and passes.
    """
    from ..rag.grounding import verify

    if not evidence:
        return {"ok": True, "supported": 0, "total": 0, "note": "no retrieval performed"}

    claims = [f"progression to {t}" for t in draft.get("target_occupations", [])]
    claims += [g.get("skill", "") for g in draft.get("skill_gaps", [])]
    claims = [c for c in claims if c]
    if not claims:
        return {"ok": True, "supported": 0, "total": 0}

    verdicts = verify(claims, evidence)
    supported = sum(1 for v in verdicts if v["supported"])
    ratio = supported / len(claims)
    return {"ok": ratio >= 0.5, "supported": supported, "total": len(claims), "ratio": round(ratio, 3)}


def run_guardrails(
    draft: dict[str, Any],
    schema: Type[BaseModel],
    evidence: list[dict],
    employee: dict,
) -> dict:
    checks = {
        "schema": check_schema(draft, schema),
        "pii": check_pii(draft),
        "fairness": check_fairness(draft, employee),
        "groundedness": check_groundedness(draft, evidence),
    }
    passed = all(c["ok"] for c in checks.values())
    return {"passed": passed, "checks": checks}
