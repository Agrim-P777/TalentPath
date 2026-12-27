"""Short-term scratchpad: per-request working memory for intermediate findings."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Scratchpad:
    """Lives for one request. The orchestrator can stash notes agents want to share
    without bloating the typed state."""

    notes: dict[str, Any] = field(default_factory=dict)

    def write(self, key: str, value: Any) -> None:
        self.notes[key] = value

    def read(self, key: str, default: Any = None) -> Any:
        return self.notes.get(key, default)
