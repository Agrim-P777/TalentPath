"""Pydantic output schemas — the structural contract every result must satisfy."""
from __future__ import annotations

from pydantic import BaseModel, Field


class SkillGap(BaseModel):
    skill: str
    essential: bool = True
    proficiency_target: str | None = None


class Opening(BaseModel):
    title: str
    match_score: float = Field(ge=0.0, le=1.0)
    rationale: str


class CareerPathResult(BaseModel):
    """The validated shape the agent system must return."""

    target_occupations: list[str] = Field(min_length=1)
    skill_gaps: list[SkillGap] = Field(default_factory=list)
    matched_openings: list[Opening] = Field(default_factory=list)
    citations: list[str] = Field(default_factory=list)

    model_config = {"extra": "forbid"}
