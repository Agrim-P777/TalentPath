# Roadmap

Phased so each phase leaves the repo in a working, demoable state.

## Phase 1 — MVP (grounded single workflow) ✅
- [x] Occupation/skill graph backend (`LocalGraph` over a bundled ESCO sample; Neo4j optional)
- [x] `graph_agent` resolves occupation + target roles + required skills from the graph
- [x] RAG retrieval over a bundled HR corpus (`LocalRetriever`; Chroma optional)
- [x] `planner` + `skillgap_agent` produce a skill-gap result
- [x] Pydantic output schema + schema-validation guardrail
- [x] Eval harness runs the gold set and reports task success + latency + cost
- [x] Gold dataset (seed set; expand toward 30–50 cases)

## Phase 2 — Multi-agent + retrieval quality ✅
- [x] `jobmatch_agent` + synthetic internal-openings dataset
- [x] Re-ranking in the retriever (two-stage recall + re-rank)
- [x] Grounding verification step (lexical claim support; feeds the groundedness guardrail)
- [x] Plan-driven conditional routing (planner selects agents; lifts tool-call accuracy)
- [x] Validator handoff/retry logic (bounded)
- [x] Long-term `profile_store` memory + retrieval injection on repeat runs

## Phase 3 — Harness, observability, safety
- [ ] LangSmith / OpenTelemetry tracing of every tool call
- [ ] Metrics dashboard (success / latency / cost over time)
- [ ] PII redaction + fairness guardrail (flag protected-attribute reasoning)
- [ ] Faithfulness LLM-judge + judge–human agreement tracking

## Phase 4 — Depth / polish
- [ ] FastAPI backend + React/TypeScript UI (profile input, live trace, result view)
- [ ] Fine-tuning mini-experiment (see `experiments/finetuning_vs_prompting.md`)
- [ ] Self-consistency / CoT prompting ablation documented in eval deltas

## JD mapping

Requirement-by-requirement, for an agentic-systems / harness-engineering role:

| JD line | Where in repo |
|---------|---------------|
| Reasoning loops, tool use, multi-step planning | `agents/planner.py`, `agents/orchestrator.py` |
| Build & maintain agent harnesses | `eval/harness.py`, `eval/metrics.py`, `tests/` |
| Context engineering (templates, windows, memory, retrieval injection) | `prompts/`, `llm.budget`, `memory/` |
| HCM ontologies / knowledge graphs | `graph/esco_loader.py`, `graph/neo4j_client.py`, `agents/graph_agent.py` |
| Multi-agent (roles, tools, handoffs) | `agents/*`, orchestrator edges |
| RAG (chunk/embed/retrieve/re-rank/grounding) | `rag/ingest.py`, `rag/retriever.py`, `rag/grounding.py` |
| Observability (logging, traces, success/latency/cost) | `observability/tracing.py`, `observability/metrics.py` |
| Safety & alignment (guardrails, validation, monitoring) | `guardrails/schemas.py`, `guardrails/validators.py` |
| Agent evaluation vs KPIs | `eval/` + `docs/EVALUATION.md` |
| Fine-tuning judgment (LoRA / prompt-tuning) | `experiments/finetuning_vs_prompting.md` |
| Prompt engineering (few-shot, CoT, self-consistency) | `prompts/` + Phase 4 ablation |
| Python; agentic framework | LangGraph throughout |
