"""Run the agent system over the gold dataset and write a scored report.

    python -m eval.harness --gold data/gold/career_pathing_gold.jsonl --out eval_runs
    python -m eval.harness compare eval_runs/<old> eval_runs/<new>
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from . import metrics

# Orchestration/control nodes aren't "tools" — exclude them from tool-call accuracy,
# which scores the agent/tool nodes the plan selected (graph/rag/skillgap/jobmatch).
CONTROL_NODES = {"planner", "validator"}


def _load_gold(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def evaluate(gold_path: Path, out_dir: Path, limit: int | None = None) -> dict:
    from talentpath.agents.orchestrator import run as run_graph

    cases = _load_gold(gold_path)[: limit or None]
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = out_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict] = []
    for case in cases:
        t0 = time.perf_counter()
        try:
            final = run_graph(request=case["request"], employee=case["employee"])
            result = final.get("result", {})
            tool_calls = final.get("tool_calls", [])
            guard = final.get("guardrail_report", {}).get("passed", False)
            error = None
        except Exception as e:  # keep the harness resilient; a crash is a failed case
            result, tool_calls, guard, error = {}, [], False, repr(e)

        latency = round(time.perf_counter() - t0, 4)
        expected = case.get("expected", {})
        tool_nodes = [t for t in tool_calls if t not in CONTROL_NODES]
        row = {
            "id": case["id"],
            "success": metrics.task_success(result, expected) if result else False,
            "tool_accuracy": metrics.tool_call_accuracy(
                tool_nodes, expected.get("expected_tool_calls", [])
            ),
            "guardrails_passed": guard,
            "latency_s": latency,
            "cost_usd": 0.0,  # TODO: pull from trace/LLMResult
            "error": error,
        }
        rows.append(row)
        (run_dir / f"{case['id']}.json").write_text(
            json.dumps({"case": case, "result": result, "row": row}, indent=2)
        )

    summary = metrics.aggregate(rows)
    summary["gold"] = str(gold_path)
    summary["run_id"] = run_id
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    return summary


def compare(old: Path, new: Path) -> None:
    o = json.loads((old / "summary.json").read_text())
    n = json.loads((new / "summary.json").read_text())
    keys = ["task_success_rate", "tool_call_accuracy", "guardrail_pass_rate",
            "latency_p50_s", "latency_p95_s", "total_cost_usd"]
    print(f"{'metric':24} {'old':>10} {'new':>10} {'delta':>10}")
    for k in keys:
        delta = n.get(k, 0) - o.get(k, 0)
        print(f"{k:24} {o.get(k,0):>10} {n.get(k,0):>10} {delta:>+10.4f}")


def main() -> None:
    ap = argparse.ArgumentParser(description="TalentPath evaluation harness")
    sub = ap.add_subparsers(dest="cmd")

    run_p = sub.add_parser("run", help="run the gold set (default)")
    run_p.add_argument("--gold", type=Path, default=Path("data/gold/career_pathing_gold.jsonl"))
    run_p.add_argument("--out", type=Path, default=Path("eval_runs"))
    run_p.add_argument("--limit", type=int, default=None)

    cmp_p = sub.add_parser("compare", help="compare two run dirs")
    cmp_p.add_argument("old", type=Path)
    cmp_p.add_argument("new", type=Path)

    # Allow bare flags (no subcommand) to mean "run".
    ap.add_argument("--gold", type=Path, default=Path("data/gold/career_pathing_gold.jsonl"))
    ap.add_argument("--out", type=Path, default=Path("eval_runs"))
    ap.add_argument("--limit", type=int, default=None)

    args = ap.parse_args()
    if args.cmd == "compare":
        compare(args.old, args.new)
    else:
        evaluate(args.gold, args.out, args.limit)


if __name__ == "__main__":
    main()
