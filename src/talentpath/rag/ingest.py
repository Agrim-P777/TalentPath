"""Ingest the HR corpus: chunk -> embed -> persist to Chroma.

Usage:
    python -m talentpath.rag.ingest --corpus data/corpus_raw --out data/chroma
"""
from __future__ import annotations

import argparse
from pathlib import Path


def chunk(text: str, size: int = 800, overlap: int = 120) -> list[str]:
    """Sliding-window character chunker (swap for token/semantic chunking later).

    Chunking choices are an eval knob — this is deliberately simple and measurable.
    """
    chunks, start = [], 0
    while start < len(text):
        end = start + size
        chunks.append(text[start:end])
        start = end - overlap
    return [c.strip() for c in chunks if c.strip()]


def ingest(corpus: Path, out: Path) -> int:
    """Chunk + embed every doc in corpus into a Chroma collection. Returns #chunks.

    TODO:
      - Embed with settings.embedding_model.
      - Store metadata: source path, role tags, chunk index (for citations + filtering).
    """
    docs = list(corpus.rglob("*.md")) + list(corpus.rglob("*.txt"))
    total = 0
    for d in docs:
        total += len(chunk(d.read_text(encoding="utf-8", errors="ignore")))
    # TODO: persist to Chroma at `out`.
    print(f"[ingest] {len(docs)} docs -> {total} chunks (persist TODO) at {out}")
    return total


def main() -> None:
    ap = argparse.ArgumentParser(description="Ingest HR corpus into the vector store")
    ap.add_argument("--corpus", type=Path, default=Path("data/corpus_raw"))
    ap.add_argument("--out", type=Path, default=Path("data/chroma"))
    args = ap.parse_args()
    ingest(args.corpus, args.out)


if __name__ == "__main__":
    main()
