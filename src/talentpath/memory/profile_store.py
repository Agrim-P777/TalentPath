"""Long-term profile store: persist employee profiles + prior recommendations.

Enables retrieval-injection on repeat interactions ("last time we suggested X; progress?").
Skeleton uses a JSON file; swap for a real store later.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ProfileStore:
    def __init__(self, path: str = "data/profiles.json"):
        self.path = Path(path)
        self._db: dict[str, Any] = {}
        if self.path.exists():
            self._db = json.loads(self.path.read_text())

    def get(self, employee_id: str) -> dict | None:
        return self._db.get(employee_id)

    def upsert(self, employee_id: str, profile: dict) -> None:
        self._db[employee_id] = profile
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self._db, indent=2))

    def prior_recommendations(self, employee_id: str) -> list[dict]:
        return (self._db.get(employee_id) or {}).get("recommendations", [])
