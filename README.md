# TalentPath

**A grounded, multi-agent HR system for internal mobility & career-pathing — built like a
harness-engineering project, with a first-class evaluation loop.**

Given an employee's current role and skills, a small team of AI agents proposes a career
path, computes skill gaps, matches internal openings, and returns a **structured,
guardrailed, and evidence-grounded** recommendation. Every run is scored against a gold
dataset, so changes are measurable rather than vibes.

It runs **offline with zero setup** (in-memory knowledge graph, local retriever, mock LLM)
and upgrades to a real stack (Neo4j + a vector DB + Claude) by flipping environment flags.

---

## Table of contents
- [Demo](#demo)
- [The idea](#the-idea)
- [Architecture](#architecture)
- [How a request flows through the system](#how-a-request-flows-through-the-system)
- [The agents](#the-agents)
- [Grounding, guardrails & memory](#grounding-guardrails--memory)
- [The evaluation harness](#the-evaluation-harness)
- [Project layout](#project-layout)
- [Quickstart](#quickstart)
- [Upgrading to the real stack](#upgrading-to-the-real-stack)
- [Design decisions & honest limitations](#design-decisions--honest-limitations)
- [Status & roadmap](#status--roadmap)

---

## Demo

The test suite passing and the evaluation harness scoring the agents against the gold
dataset — fully offline, no API keys:

![TalentPath terminal demo: tests pass, eval harness scores the agents](diagrams/demo.gif)

A single recommendation (`talentpath run`), abbreviated:

```text
result:
  target_occupations: [Senior Software Developer, Software Architect]
  skill_gaps:          [architecture patterns, cloud architecture, code review,
                        mentoring, system design]
  citations:           [career_paths.md#1, learning.md#0, ...]
guardrails: schema ✓  pii ✓  fairness ✓  groundedness ✓  → passed
tool calls: [planner, graph_agent, rag_agent, skillgap_agent, validator]
```

## The idea

Most "AI agent" demos are a single prompt with some tool calls and **no way to tell whether
a change made things better or worse**. TalentPath treats the agent as a *system under test*:

1. **Structured knowledge first.** Reasoning is grounded in a knowledge graph of occupations
   and skills (the [ESCO](https://esco.ec.europa.eu/) ontology), so the gaps are computed
   from facts, not hallucinated.
2. **Everything is checked.** Each result passes schema, PII, fairness, and groundedness
   guardrails before it's returned.
3. **Everything is measured.** A gold dataset + metrics (task success, tool-call accuracy,
   latency, cost, guardrail pass-rate) make iteration a numbers game.

## Architecture

TalentPath is a **LangGraph state machine**. Each node is an agent with one job; the edges
encode the plan and the retry logic. A single typed `AgentState` object flows between nodes.

![TalentPath architecture — orchestrator, agents, pluggable backends, guardrails, memory, and the evaluation harness](diagrams/architecture.png)

Two things make it more than a straight line:

- **Plan-driven routing.** `rag_agent` and `jobmatch_agent` run **only when the planner's
  plan includes them** (conditional edges). "Only list the skill gaps" skips retrieval and
  matching; "which internal roles could I move into" adds job-match.
- **Bounded retry/handoff.** If a guardrail fails, the validator hands control back to
  grounding, up to `max_retries`, then returns the best effort.

If `langgraph` isn't installed, an equivalent **sequential executor** runs the same pipeline,
so the project works with a minimal dependency set.

### Compiled pipeline

The actual compiled LangGraph, printed by `talentpath graph`. Note the conditional branches
out of `graph_agent` (→ `rag_agent` or straight to `skillgap_agent`) and `skillgap_agent`
(→ `jobmatch_agent` or `validator`), driven by the planner's plan:

```text
                             +-----------+
                             | __start__ |
                             +-----------+
                                    *
                              +---------+
                              | planner |
                              +---------+
                                    *
                            +-------------+
                            | graph_agent |
                         ...+-------------+....
                     ....          .           ....
    +-----------+                  .                      ...
    | rag_agent |               ...                         .
    +-----------+              .                            .
               ***          ...                             .
             +----------------+                             .
             | skillgap_agent |                             .
             +----------------+                             .
               ..           ...                             .
+----------------+             ..                        ...
| jobmatch_agent |              .                    ....
+----------------+****          .               ....
                     ****       .           ....
                             +-----------+
                             | validator |
                             +-----------+
                                    .
                              +---------+
                              | __end__ |
                              +---------+
```

## How a request flows through the system

Take: *"What internal roles could this data analyst move into, and what are the gaps?"*

1. **planner** reads the request → plan = `[graph_agent, rag_agent, skillgap_agent, jobmatch_agent]`
   (it saw "roles" + "move into", so job-match is included).
2. **graph_agent** resolves `Data Analyst` in the graph, finds target roles
   (`Data Scientist`, `Analytics Engineer`), and returns the union of their required skills.
3. **rag_agent** retrieves supporting HR-corpus passages for those targets (two-stage:
   recall by query, then re-rank by target-skill coverage), attaching a `source` to each hit.
4. **skillgap_agent** diffs the employee's current skills against the required skills — a
   deterministic set operation over graph facts (nothing invented).
5. **jobmatch_agent** scores synthetic internal openings by occupation match + skill overlap.
6. **validator** assembles a typed result, runs all guardrails (including grounding
   verification against the retrieved passages), computes the memory delta, and either
   finishes or triggers a bounded retry.

## The agents

| Node | Responsibility | Notable |
|------|----------------|---------|
| `planner` | Turn the request into a tool plan | Rule-based today; LLM seam wired (`get_llm`) for Phase 4 |
| `graph_agent` | Ground in the occupation/skills graph | Pluggable backend: `LocalGraph` (default) or Neo4j |
| `rag_agent` | Retrieve + re-rank supporting HR context | Pluggable: `LocalRetriever` (default) or Chroma |
| `skillgap_agent` | Compute current → target skill gaps | Deterministic set logic over graph facts |
| `jobmatch_agent` | Rank internal openings | Scores `data/openings.jsonl` |
| `validator` | Validate, guardrail, decide retry, memory delta | Owns the control flow out |

## Grounding, guardrails & memory

- **Grounding verification** (`rag/grounding.py`): derives claims from the result (target
  roles + skill gaps) and checks each against the retrieved evidence by token coverage. The
  groundedness guardrail passes only if enough claims are supported — a *real* signal, not
  "did we attach a citation". (An LLM-judge faithfulness check is the Phase 3 drop-in.)
- **Guardrails** (`guardrails/`): a Pydantic **schema** contract (`CareerPathResult`), **PII**
  detection, a **fairness** check that flags protected-attribute terms using word-boundary
  matching (so a skill like *management* doesn't false-positive on *age*), and the
  **groundedness** check above. The validator aggregates them into a pass/fail report.
- **Long-term memory** (`memory/profile_store.py`): for a known `employee_id`, prior
  recommendations are injected at the start of a run and the new one is persisted at the
  end. A repeat run reports a **memory delta** (`new_targets_since_last`,
  `previously_recommended_targets`) — the retrieval-injection pattern for repeat interactions.

## The evaluation harness

The harness is the point of the project — it turns "feels better" into numbers.

- **Gold dataset**: `data/gold/career_pathing_gold.jsonl` — each case has a request, an
  employee, and `expected` assertions (target occupations, must-include skills, the expected
  tool plan, grounding expectation).
- **Metrics** (`eval/metrics.py`, pure/unit-tested): task success rate, tool-call accuracy
  (Jaccard over the *tool* nodes, excluding orchestration), guardrail pass-rate, latency
  p50/p95, cost.
- **Run & compare**:
  ```bash
  make eval                                   # scores the gold set → eval_runs/<ts>/summary.json
  python -m eval.harness compare <old> <new>  # metric deltas for a change
  ```
- **Latest offline run** (bundled sample graph + mock LLM) — this validates *plumbing and
  routing*, not recommendation quality (the sample graph + gold set are consistent by
  construction; the real test is full ESCO + Claude):

| case | task success | tool-call acc. | guardrails | latency (s) |
|------|:---:|:---:|:---:|:---:|
| gold_0001 | ✅ | 1.00 | ✅ | 0.73 |
| gold_0002 | ✅ | 1.00 | ✅ | 0.014 |
| gold_0003 | ✅ | 1.00 | ✅ | 0.007 |
| gold_0004 | ✅ | 1.00 | ✅ | 0.007 |
| gold_0005 | ✅ | 1.00 | ✅ | 0.006 |

```json
// eval_runs/<timestamp>/summary.json
{
  "n_cases": 5,
  "task_success_rate": 1.0,
  "tool_call_accuracy": 1.0,
  "guardrail_pass_rate": 1.0,
  "latency_p50_s": 0.0074,
  "latency_p95_s": 0.7345,
  "total_cost_usd": 0.0
}
```

*(The first case is slower purely from cold imports; `compare` tracks regressions run-to-run.)*

## Project layout

```
src/talentpath/
  agents/        planner, graph_agent, rag_agent, skillgap_agent, jobmatch_agent,
                 validator, orchestrator (LangGraph wiring), state (typed AgentState)
  graph/         get_graph() factory · LocalGraph (default) · neo4j_client · esco_loader
  rag/           get_retriever() factory · local_retriever (2-stage) · retriever (Chroma) ·
                 grounding (claim verification) · ingest
  guardrails/    schemas (Pydantic) · validators (schema/PII/fairness/groundedness)
  memory/        profile_store (long-term) · scratchpad (short-term)
  observability/ tracing · metrics
  llm.py         LLM (Anthropic) · MockLLM · get_llm() · token budgeting
  config.py      env-driven settings + run-mode flags
eval/            harness · metrics · (gold dataset under data/)
data/            esco_sample/ · corpus_sample/ · openings.jsonl · gold/ · examples/
docs/            ARCHITECTURE.md · EVALUATION.md · ROADMAP.md
diagrams/        architecture.png · demo.gif · demo.tape (VHS script)
tests/           offline end-to-end + unit tests
```

## Quickstart

Offline-first: no Neo4j, no vector DB, no API key needed to run or evaluate.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .                     # lightweight core only

python -m talentpath.cli run --employee data/examples/employee_0001.json
make eval                            # or: python -m eval.harness
make test                            # pytest
```

## Upgrading to the real stack

Each capability is an env flag + an optional dependency group — no code changes.

| Capability | Flag | Install | Then |
|------------|------|---------|------|
| Real Claude LLM | `TALENTPATH_LLM=anthropic` (+ `ANTHROPIC_API_KEY`) | `pip install -e ".[anthropic]"` | — |
| Neo4j graph (full ESCO) | `TALENTPATH_GRAPH=neo4j` | `pip install -e ".[neo4j]"` | `make load-esco` |
| Chroma vector retriever | `TALENTPATH_RETRIEVER=chroma` | `pip install -e ".[vector]"` | `make ingest` |

See [data/README.md](data/README.md) for obtaining the full ESCO dataset.

## Design decisions & honest limitations

- **Skill gaps are deterministic, not generated.** The gap is a set difference over graph
  facts; the LLM's job is phrasing/planning, not inventing gaps. This is a safety choice for
  an HR context.
- **Offline backends are real but simple.** `LocalGraph` is an in-memory sample; the local
  retriever and grounding checks are lexical (token overlap), not embeddings. They exist so
  the pipeline runs and is testable anywhere — the embedding/cross-encoder/LLM-judge versions
  are drop-ins behind the same interfaces.
- **The bundled sample graph + gold set are consistent by construction**, so the offline
  metrics are 1.0. That proves routing/plumbing/guardrails — it is *not* a benchmark of
  recommendation quality. Full ESCO + a larger, independently-authored gold set is the real
  evaluation (next up).
- **Planning is rule-based** for now; the LLM seam is wired so it can become model-driven
  without touching callers.

## Status & roadmap

**Phases 1 & 2 complete and runnable offline**: grounded single workflow, multi-agent
pipeline, plan-driven routing, re-ranking retriever, grounding verification, bounded retry,
long-term memory, and the evaluation harness. See [docs/ROADMAP.md](docs/ROADMAP.md) for
Phase 3 (LangSmith/OTel tracing dashboards, LLM-judge faithfulness) and Phase 4 (FastAPI +
React/TS UI, a LoRA-vs-prompting experiment, prompting ablations).

## License

MIT — portfolio/educational project. Uses ESCO under its own terms; no proprietary data.
