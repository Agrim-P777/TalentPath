# Experiment: fine-tuning vs. prompting vs. retrieval

**Question the JD asks you to answer:** when do you fine-tune (LoRA / prompt-tuning) vs.
just prompt or retrieve? This experiment produces a defensible, data-backed answer on a
small, well-scoped subtask so the tradeoff is concrete in an interview.

## Subtask

**Skill normalization / classification:** map a free-text skill phrase (e.g. "building
REST services", "k8s") to a canonical ESCO skill node. This is a narrow, high-volume,
latency-sensitive step inside `graph_agent` — exactly the kind of task where fine-tuning
*might* beat prompting.

## Arms

1. **Prompting** — few-shot + chain-of-thought with Claude, ESCO candidates injected via retrieval.
2. **Retrieval-only** — embed the phrase, nearest-neighbour over ESCO skill embeddings, no LLM.
3. **LoRA fine-tune** — a small open model (e.g. 1–3B) fine-tuned with PEFT/LoRA on
   (phrase → ESCO URI) pairs mined from ESCO alt-labels + synthetic paraphrases.

## Metrics

Top-1 / top-3 accuracy on a held-out set, plus **latency** and **cost per 1k calls**.
Decision rule stated up front: prefer the cheapest arm within 2 pts of the best accuracy.

## Hypothesis (to confirm/refute)

Retrieval-only is likely strong and nearly free; prompting wins on messy phrases; LoRA
only pays off if (a) retrieval+prompting plateau below target accuracy **and** (b) call
volume is high enough that the per-call latency/cost win amortizes training. Write up the
actual result — including if fine-tuning *loses*, which is itself the valuable finding.

## Deliverable

A short `RESULTS.md` with the accuracy/latency/cost table and a one-paragraph
recommendation. Keep the training script in `experiments/lora/` behind the `ft` extra.
