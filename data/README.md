# Data

TalentPath grounds on **ESCO** (European Skills, Competences, Qualifications and
Occupations) plus a small synthetic HR corpus. No proprietary or real employee data is
used or committed.

## ESCO (knowledge graph)

ESCO is free. Download the CSV classification bundle and unzip it into `data/esco/`:

1. Go to https://esco.ec.europa.eu/en/use-esco/download
2. Download the **ESCO classification – CSV** bundle (current version, English).
3. Unzip into `data/esco/` so you have e.g.:
   ```
   data/esco/occupations_en.csv
   data/esco/skills_en.csv
   data/esco/occupationSkillRelations_en.csv
   ```
4. Load into Neo4j: `make load-esco`

> `data/esco/` is git-ignored — do not commit the dumps (size + license hygiene).

### Graph model

```
(:Occupation {uri, label, iscoGroup})
(:Skill {uri, label, skillType, reuseLevel})
(:Occupation)-[:ESSENTIAL_SKILL]->(:Skill)
(:Occupation)-[:OPTIONAL_SKILL]->(:Skill)
(:Occupation)-[:BROADER]->(:Occupation)   // ISCO hierarchy
```

## HR corpus (RAG)

Put plain-text / markdown HR policy & role-description docs in `data/corpus_raw/`
(synthetic samples are fine and recommended — never use real policies you can't share).
`make ingest` chunks and embeds them into `data/chroma/`.

## Gold evaluation set

`data/gold/career_pathing_gold.jsonl` — hand-authored cases with expected outcomes.
This IS committed (it's the contract the harness scores against). See
[../docs/EVALUATION.md](../docs/EVALUATION.md).

## Examples

`data/examples/employee_0001.json` — a sample employee profile used by `make run`.
