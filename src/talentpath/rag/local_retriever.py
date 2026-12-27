"""Local token-overlap retriever with a two-stage recall + re-rank (default, zero setup).

Stage 1 (recall): find candidate chunks by raw token overlap with the query.
Stage 2 (re-rank): re-score the candidate pool by a blend of query overlap AND coverage
of the target-role skills/occupations passed in `filters`, so role-relevant context rises
to the top. Same `search()` surface as the Chroma retriever (swappable via settings).
A cross-encoder re-ranker is a Phase 3 drop-in behind this same two-stage shape.
"""
from __future__ import annotations

import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CORPUS_DIR = PROJECT_ROOT / "data" / "corpus_sample"

_TOKEN = re.compile(r"[a-z0-9]+")


def _tok(s: str) -> set[str]:
    return set(_TOKEN.findall((s or "").lower()))


class LocalRetriever:
    def __init__(self, corpus_dir: Path | str = DEFAULT_CORPUS_DIR, top_k: int = 4, pool_size: int = 16):
        self.top_k = top_k
        self.pool_size = pool_size
        self.docs: list[dict] = []
        for f in sorted(Path(corpus_dir).glob("*.md")):
            text = f.read_text(encoding="utf-8", errors="ignore")
            for i, para in enumerate(p.strip() for p in text.split("\n\n")):
                if para and not para.startswith("#"):
                    self.docs.append({"text": para, "source": f"{f.name}#{i}", "_tok": _tok(para)})

    def _target_tokens(self, filters: dict | None) -> set[str]:
        toks: set[str] = set()
        if filters:
            for v in filters.values():
                items = v if isinstance(v, (list, tuple)) else [v]
                for item in items:
                    toks |= _tok(str(item))
        return toks

    def search(self, query: str, filters: dict | None = None) -> list[dict]:
        qtok = _tok(query)
        ttok = self._target_tokens(filters)

        # Stage 1 — recall by query overlap (fall back to all docs if nothing matches).
        pool = [d for d in self.docs if qtok & d["_tok"]] or list(self.docs)
        pool.sort(key=lambda d: len(qtok & d["_tok"]), reverse=True)
        pool = pool[: self.pool_size]

        # Stage 2 — re-rank by query overlap blended with target-skill coverage.
        ranked = []
        for d in pool:
            q_score = len(qtok & d["_tok"]) / max(1, len(qtok))
            t_score = (len(ttok & d["_tok"]) / max(1, len(ttok))) if ttok else 0.0
            score = round(0.5 * q_score + 0.5 * t_score, 3)
            ranked.append({
                "text": d["text"],
                "source": d["source"],
                "score": score,
                "recall_score": round(q_score, 3),
            })
        ranked.sort(key=lambda h: h["score"], reverse=True)
        return ranked[: self.top_k]
