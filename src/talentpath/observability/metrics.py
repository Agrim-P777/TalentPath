"""Run-level metrics aggregated from a trace (latency, cost, tool calls)."""
from __future__ import annotations


def run_metrics(trace: list[dict], llm_results: list | None = None) -> dict:
    """Summarize one agent run."""
    latency = round(sum(s.get("duration_s", 0.0) for s in trace), 4)
    tool_calls = [s.get("name") for s in trace if s.get("name")]
    cost = 0.0
    tokens_in = tokens_out = 0
    for r in llm_results or []:
        cost += getattr(r, "cost_usd", 0.0)
        tokens_in += getattr(r, "input_tokens", 0)
        tokens_out += getattr(r, "output_tokens", 0)
    return {
        "latency_s": latency,
        "tool_calls": tool_calls,
        "n_tool_calls": len(tool_calls),
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "cost_usd": round(cost, 6),
    }
