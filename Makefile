.PHONY: install lint test load-esco ingest run eval clean

install:
	python -m venv .venv && . .venv/bin/activate && pip install -e ".[dev,obs]"

lint:
	ruff check src eval tests
	mypy src

test:
	pytest

load-esco:
	python -m talentpath.graph.esco_loader --source data/esco --wipe

ingest:
	python -m talentpath.rag.ingest --corpus data/corpus_raw --out $(CHROMA_PATH)

run:
	python -m talentpath.cli run --employee data/examples/employee_0001.json

eval:
	python -m eval.harness --gold data/gold/career_pathing_gold.jsonl --out eval_runs

clean:
	rm -rf .pytest_cache .ruff_cache .mypy_cache eval_runs traces
