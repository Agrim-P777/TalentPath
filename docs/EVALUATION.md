# Evaluation harness

The harness is the point of the project. It turns "the agent feels better" into numbers.

## Gold dataset

`data/gold/career_pathing_gold.jsonl` — one JSON object per line:

```json
{
  "id": "gold_0001",
  "request": "Suggest a 2-year career path for this employee and the top skill gaps.",
  "employee": { "occupation": "Software Developer", "skills": ["Python", "SQL", "REST APIs"] },
  "expected": {
    "target_occupations": ["Senior Software Developer", "Software Architect"],
    "must_include_skills": ["system design", "cloud architecture"],
    "expected_tool_calls": ["graph_agent", "skillgap_agent", "jobmatch_agent"],
    "must_be_grounded": true
  }
}
```

## Metrics (`eval/metrics.py`)

| Metric | Definition |
|--------|------------|
| **Task success rate** | Fraction of cases where the result satisfies the case's `expected` assertions (target occupations overlap + required skills present) |
| **Tool-call accuracy** | Jaccard overlap between tool calls actually made and `expected_tool_calls` |
| **Retrieval faithfulness** | Share of result claims supported by a retrieved chunk or graph fact (LLM-as-judge + citation check) |
| **Retrieval precision/recall** | Against labeled relevant chunks, where available |
| **Latency** | Wall-clock per run (p50 / p95) |
| **Cost** | Tokens × model price per run (from the trace) |
| **Guardrail pass rate** | Fraction of runs passing schema + PII + fairness checks without retry |

## Running

```bash
make eval                 # full gold set, writes eval_runs/<timestamp>/
python -m eval.harness --gold data/gold/career_pathing_gold.jsonl --limit 10
```

Output: a per-case JSONL of results + traces, and a `summary.json` with aggregate
metrics. Commit `summary.json` deltas in PRs so changes are reviewable.

## Regression workflow

1. Make a change (prompt, retrieval, agent wiring).
2. `make eval` → new `summary.json`.
3. `python -m eval.harness compare <old> <new>` prints metric deltas.
4. A change is only "better" if success/faithfulness go up without latency/cost
   regressions beyond a threshold.

## LLM-as-judge honesty

Faithfulness uses an LLM judge. To keep it honest: the judge sees only the generated
claim + the cited evidence and answers supported/unsupported with a reason; we spot-check
a sample by hand and track judge–human agreement in `eval/metrics.py`.
