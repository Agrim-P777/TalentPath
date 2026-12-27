"""Shared LangGraph state passed between agent nodes."""
from __future__ import annotations

from typing import Annotated, Any, TypedDict
from operator import add


class AgentState(TypedDict, total=False):
    # --- input ---
    request: str
    employee: dict[str, Any]

    # --- planner ---
    plan: list[str]

    # --- grounding (graph agent) ---
    occupation_uri: str
    target_occupations: list[dict[str, Any]]
    required_skills: list[dict[str, Any]]  # [{label, proficiency, essential}]

    # --- retrieval (rag agent) ---
    retrieved: list[dict[str, Any]]  # [{text, source, score}]
    grounded_claims: list[dict[str, Any]]

    # --- domain agents ---
    skill_gaps: list[dict[str, Any]]
    matched_openings: list[dict[str, Any]]

    # --- output + validation ---
    result: dict[str, Any]
    guardrail_report: dict[str, Any]
    retries: int

    # --- long-term memory ---
    prior_recommendations: list[dict[str, Any]]
    memory_delta: dict[str, Any]

    # --- observability (accumulated across nodes) ---
    tool_calls: Annotated[list[str], add]
    trace: Annotated[list[dict[str, Any]], add]
