"""Smoke tests for the pure, dependency-light pieces (guardrails + eval metrics).

These run without langgraph / neo4j / an API key, so CI stays fast and the harness logic
itself is covered. Agent-integration tests belong in a separate, marked suite.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from talentpath.guardrails.validators import (  # noqa: E402
    check_pii, check_fairness, run_guardrails,
)
from talentpath.guardrails.schemas import CareerPathResult  # noqa: E402
from eval import metrics  # noqa: E402


def test_schema_rejects_empty_targets():
    bad = {"target_occupations": [], "skill_gaps": [], "matched_openings": [], "citations": []}
    report = run_guardrails(bad, CareerPathResult, evidence=[], employee={})
    assert report["checks"]["schema"]["ok"] is False


def test_fairness_flags_protected_terms():
    draft = {"target_occupations": ["Manager"], "rationale": "good fit given their age"}
    assert check_fairness(draft, employee={})["ok"] is False


def test_pii_detects_email():
    assert check_pii({"note": "reach me at a@b.com"})["ok"] is False


def test_task_success_overlap():
    result = {"target_occupations": ["Software Architect"],
              "skill_gaps": [{"skill": "system design"}]}
    expected = {"target_occupations": ["Software Architect", "Senior Software Developer"],
                "must_include_skills": ["system design"]}
    assert metrics.task_success(result, expected) is True


def test_jaccard_bounds():
    assert metrics.jaccard([], []) == 1.0
    assert metrics.jaccard(["a"], ["a", "b"]) == 0.5
    assert metrics.tool_call_accuracy(["x"], ["y"]) == 0.0


def test_end_to_end_offline_run():
    """The full pipeline runs offline (local graph + retriever + mock LLM) and produces a
    guardrail-passing, grounded career-path result."""
    from talentpath.agents.orchestrator import run

    final = run(
        request="Suggest a 2-year career path and the top skill gaps.",
        employee={"occupation": "Software Developer", "skills": ["Python", "SQL", "Git"]},
    )
    result = final["result"]
    assert result["target_occupations"]  # grounded in the graph
    assert any(g["skill"] == "system design" for g in result["skill_gaps"])
    assert final["guardrail_report"]["passed"] is True
    assert "graph_agent" in final["tool_calls"]


def test_gold_case_task_success_offline():
    """Every bundled gold case should pass task_success on the offline stack."""
    import json
    from pathlib import Path
    from talentpath.agents.orchestrator import run

    gold = Path(__file__).parent.parent / "data" / "gold" / "career_pathing_gold.jsonl"
    cases = [json.loads(l) for l in gold.read_text().splitlines() if l.strip()]
    for case in cases:
        final = run(request=case["request"], employee=case["employee"])
        assert metrics.task_success(final["result"], case["expected"]), case["id"]


def test_plan_driven_routing():
    """The planner selects agents from the request: job-match only when roles are asked
    about; retrieval skipped for a bare 'only the gaps' request."""
    from talentpath.agents.planner import plan

    roles = plan({"request": "Which internal roles could I move into?"})["plan"]
    assert "jobmatch_agent" in roles and "rag_agent" in roles

    gaps_only = plan({"request": "Only list the skill gaps."})["plan"]
    assert "jobmatch_agent" not in gaps_only and "rag_agent" not in gaps_only


def test_tool_call_accuracy_perfect_on_gold():
    """With plan-driven routing, the selected tool nodes should match the gold exactly."""
    import json
    from pathlib import Path
    from talentpath.agents.orchestrator import run

    gold = Path(__file__).parent.parent / "data" / "gold" / "career_pathing_gold.jsonl"
    cases = [json.loads(l) for l in gold.read_text().splitlines() if l.strip()]
    for case in cases:
        final = run(request=case["request"], employee=case["employee"])
        tool_nodes = [t for t in final["tool_calls"] if t not in ("planner", "validator")]
        assert metrics.tool_call_accuracy(
            tool_nodes, case["expected"]["expected_tool_calls"]
        ) == 1.0, case["id"]


def test_retriever_reranks_and_scores():
    """Two-stage retriever returns scored hits, ranked, biased toward target skills."""
    from talentpath.rag.local_retriever import LocalRetriever

    hits = LocalRetriever().search(
        "career path for a software developer",
        filters={"roles": ["Software Architect"]},
    )
    assert hits and all("score" in h and "source" in h for h in hits)
    assert hits == sorted(hits, key=lambda h: h["score"], reverse=True)


def test_grounding_verify_supports_known_claim():
    from talentpath.rag.grounding import verify

    evidence = [{"source": "doc#0", "text": "Data Scientist roles need Python and machine learning."}]
    out = {v["claim"]: v for v in verify(["machine learning", "quantum physics"], evidence)}
    assert out["machine learning"]["supported"] is True
    assert out["quantum physics"]["supported"] is False


def test_long_term_memory_delta(tmp_path, monkeypatch):
    """A repeat run for the same employee_id surfaces prior recommendations."""
    from talentpath.agents import orchestrator
    from talentpath.memory.profile_store import ProfileStore

    store_path = str(tmp_path / "profiles.json")
    monkeypatch.setattr(orchestrator, "ProfileStore", lambda *_a, **_k: ProfileStore(store_path))

    emp = {"employee_id": "emp_test", "occupation": "Software Developer", "skills": ["Python"]}
    first = orchestrator.run(request="Suggest a career path.", employee=emp)
    assert not first.get("memory_delta")  # nothing prior on the first run

    second = orchestrator.run(request="Suggest a career path.", employee=emp)
    assert second["memory_delta"]["prior_runs"] == 1
    assert "senior software developer" in second["memory_delta"]["previously_recommended_targets"]
