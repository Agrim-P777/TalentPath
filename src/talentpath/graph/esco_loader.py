"""Load the ESCO CSV bundle into Neo4j.

Usage:
    python -m talentpath.graph.esco_loader --source data/esco --wipe

Expects the ESCO CSV classification files in --source (see data/README.md). Builds:
    (:Occupation)-[:ESSENTIAL_SKILL|OPTIONAL_SKILL]->(:Skill)
    (:Occupation)-[:BROADER]->(:Occupation)
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

from ..config import settings


def _rows(path: Path):
    with path.open(newline="", encoding="utf-8") as f:
        yield from csv.DictReader(f)


def load(source: Path, wipe: bool = False) -> None:
    """Stream the ESCO CSVs into Neo4j with batched MERGEs.

    TODO:
      - MERGE occupations_en.csv -> (:Occupation {uri,label,iscoGroup})
      - MERGE skills_en.csv -> (:Skill {uri,label,skillType,reuseLevel})
      - MERGE occupationSkillRelations_en.csv -> ESSENTIAL/OPTIONAL edges
      - Create indexes on uri + a full-text index on label (for resolve_occupation)
    """
    from neo4j import GraphDatabase

    driver = GraphDatabase.driver(
        settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password)
    )
    with driver.session() as session:
        if wipe:
            session.run("MATCH (n) DETACH DELETE n")
        session.run("CREATE INDEX occ_uri IF NOT EXISTS FOR (o:Occupation) ON (o.uri)")
        session.run("CREATE INDEX skill_uri IF NOT EXISTS FOR (s:Skill) ON (s.uri)")
        # TODO: batch-load the three CSVs here using _rows(source / "...").
    driver.close()
    print(f"[esco_loader] loaded from {source} (wipe={wipe}) — TODO: implement batches")


def main() -> None:
    ap = argparse.ArgumentParser(description="Load ESCO CSVs into Neo4j")
    ap.add_argument("--source", type=Path, default=Path("data/esco"))
    ap.add_argument("--wipe", action="store_true")
    args = ap.parse_args()
    load(args.source, wipe=args.wipe)


if __name__ == "__main__":
    main()
