# Architecture

TalentPath is a LangGraph state machine. Each node is an agent with a narrow
responsibility; the graph edges encode the plan and the handoff/retry logic. State is a
single typed object (`talentpath.agents.state.AgentState`) passed between nodes.

## Agents / nodes

| Node | Responsibility | Key tools |
|------|----------------|-----------|
| `planner` | Decompose the request into an ordered plan; decide which agents to invoke | — (LLM reasoning) |
| `graph_agent` | Ground reasoning in ESCO: resolve the employee's occupation, related occupations, required skills + proficiency levels | `neo4j_client.query` |
| `rag_agent` | Retrieve + re-rank from the HR policy/role corpus; verify grounding | `retriever.search`, `grounding.verify` |
| `skillgap_agent` | Compute gaps between current skills and target-role required skills | `graph_agent` outputs |
| `jobmatch_agent` | Rank internal openings against the target profile | openings tool (synthetic) |
| `validator` | Validate output schema, groundedness, PII, fairness; trigger retry/handoff | guardrail validators |

## Control flow & handoffs

```
START ─▶ planner ─▶ graph_agent ─▶ rag_agent ─▶ skillgap_agent ─▶ jobmatch_agent ─▶ validator ─▶ END
                         ▲                                                              │
                         └───────────────── retry (bounded) ◀───────────────────────────┘
```

- The **planner** writes `state.plan` (a list of steps). The orchestrator uses it to
  decide conditional edges (e.g., skip `jobmatch` if the request is "skill gap only").
- The **validator** can send control back to a specific node if a guardrail fails
  (bounded by `state.retries` to avoid loops).

## Context engineering

- **Prompt templates** live in `src/talentpath/prompts/*.md`, one per agent, versioned.
- **Context budgeting**: `talentpath.llm.budget` trims retrieved context to a token
  ceiling (per-agent) using `tiktoken`, preferring higher-ranked chunks and graph facts.
- **Memory**:
  - *Short-term*: `memory.scratchpad` holds the running plan + intermediate findings for
    the current request.
  - *Long-term*: `memory.profile_store` persists the employee profile and prior
    recommendations for retrieval-injection on repeat interactions.
- **Retrieval injection**: graph facts and re-ranked chunks are injected into each agent
  prompt as a bounded, cited context block (so the validator can check grounding).

## Why a knowledge graph *and* RAG

- The **graph** gives precise, structured domain facts (occupation→skill→proficiency)
  that are hard to get reliably from free text — this is the "grounding in HCM ontology"
  piece.
- **RAG** covers unstructured policy/role docs.
- The validator cross-checks generated claims against both, which is how we get a real
  groundedness signal instead of a vibe.
