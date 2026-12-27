"""Grounding verification: are generated claims supported by retrieved evidence?

Offline-first lexical check: a claim is supported if enough of its content tokens are
covered by some evidence chunk. The validator uses this to compute a real groundedness
signal instead of merely checking that citations exist. (An LLM-judge faithfulness check
is Phase 3; swap it in behind this same interface.)
"""
from __future__ import annotations

import re

_TOKEN = re.compile(r"[a-z0-9]+")
_STOP = {"to", "a", "an", "the", "of", "and", "or", "into", "for", "progression"}
SUPPORT_THRESHOLD = 0.6


def _tok(s: str) -> set[str]:
    return {t for t in _TOKEN.findall((s or "").lower()) if t not in _STOP}


def verify(claims: list[str], evidence: list[dict]) -> list[dict]:
    """Return, per claim, whether it is supported and by which source.

    Returns [{claim, supported: bool, source, coverage}].
    """
    ev = [(e.get("source"), _tok(e.get("text", ""))) for e in evidence]
    out: list[dict] = []
    for c in claims:
        ctok = _tok(c)
        best_src, best_cov = None, 0.0
        if ctok:
            for src, etok in ev:
                cov = len(ctok & etok) / len(ctok)
                if cov > best_cov:
                    best_cov, best_src = cov, src
        supported = best_cov >= SUPPORT_THRESHOLD
        out.append({
            "claim": c,
            "supported": supported,
            "source": best_src if supported else None,
            "coverage": round(best_cov, 3),
        })
    return out
