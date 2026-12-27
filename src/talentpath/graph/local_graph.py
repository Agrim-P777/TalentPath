"""Local embedded knowledge-graph backend (default, zero external services).

Loads a small ESCO-style sample from data/esco_sample/*.csv into memory, exposing the same
interface as Neo4jClient so the two are swappable via settings.graph_backend. This is what
lets the whole pipeline (and `make eval`) run with no database.
"""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SAMPLE_DIR = PROJECT_ROOT / "data" / "esco_sample"

_TRUE = {"1", "true", "yes", "essential", "y", "t"}


def _read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


class LocalGraph:
    """In-memory occupation/skill graph with the Neo4jClient method surface."""

    def __init__(self, sample_dir: Path | str = DEFAULT_SAMPLE_DIR):
        self.dir = Path(sample_dir)
        self.occupations: dict[str, str] = {
            r["label"].strip().lower(): r["label"].strip() for r in _read(self.dir / "occupations.csv")
        }
        self.occ_skills: dict[str, list[tuple[str, bool]]] = defaultdict(list)
        for r in _read(self.dir / "occupation_skills.csv"):
            essential = str(r.get("essential", "true")).strip().lower() in _TRUE
            self.occ_skills[r["occupation"].strip().lower()].append((r["skill"].strip(), essential))
        self.targets: dict[str, list[str]] = defaultdict(list)
        for r in _read(self.dir / "occupation_targets.csv"):
            self.targets[r["occupation"].strip().lower()].append(r["target"].strip())

    def resolve_occupation(self, text: str) -> str:
        key = (text or "").strip().lower()
        if key in self.occupations:
            return self.occupations[key]
        for k, v in self.occupations.items():  # loose fallback
            if key and (key in k or k in key):
                return v
        return (text or "").strip()

    def related_occupations(self, occupation: str) -> list[dict]:
        key = (occupation or "").strip().lower()
        return [{"label": lbl} for lbl in self.targets.get(key, [])]

    def required_skills(self, occupations: list[str]) -> list[dict]:
        """Union of essential/optional skills across the given (target) occupations."""
        seen: dict[str, dict] = {}
        for occ in occupations:
            for skill, essential in self.occ_skills.get((occ or "").strip().lower(), []):
                if skill not in seen:
                    seen[skill] = {"label": skill, "essential": bool(essential), "proficiency": None}
        return sorted(seen.values(), key=lambda s: (not s["essential"], s["label"]))

    def close(self) -> None:
        pass
