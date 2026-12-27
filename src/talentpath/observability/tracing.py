"""Tracing: record every node + tool call with timing and token cost.

The graph already accumulates a `trace` list in state. This module persists traces to
disk (and optionally mirrors to LangSmith/OTel when the `obs` extra is installed).
"""
from __future__ import annotations

import json
import time
from contextlib import contextmanager
from pathlib import Path

from ..config import settings


@contextmanager
def span(name: str, sink: list[dict]):
    """Time a block and append a span record to `sink`."""
    start = time.perf_counter()
    rec: dict = {"name": name, "start": start}
    try:
        yield rec
    finally:
        rec["duration_s"] = round(time.perf_counter() - start, 4)
        sink.append(rec)


def persist_trace(run_id: str, trace: list[dict]) -> Path:
    out = Path(settings.trace_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{run_id}.json"
    path.write_text(json.dumps(trace, indent=2))
    return path
