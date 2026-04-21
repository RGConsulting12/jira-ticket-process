"""Classifier output contract."""

from __future__ import annotations

from typing import Any

from pydantic import Field

from jira_pipeline.contracts.base import DomainModel


class CandidateValueStreamScore(DomainModel):
    schema_version: str = Field(default="1.0.0")
    value_stream_id: str
    score: float = Field(ge=0.0, description="Combined normalized score (0–1 scale after batch norm).")
    rule_score: float = Field(ge=0.0)
    semantic_score: float | None = Field(None, ge=0.0, le=1.0)
    rank: int = Field(ge=1)


class RequirementClassification(DomainModel):
    schema_version: str = Field(default="1.0.0")
    classification_id: str
    requirement_id: str
    primary_value_stream: str | None = Field(
        None,
        description="Set only when confidence and margin pass thresholds; otherwise None to avoid misleading assignment.",
    )
    secondary_value_streams: list[str] = Field(default_factory=list)
    candidate_value_streams: list[CandidateValueStreamScore] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    needs_review: bool = False
    rationale: str = ""
    matched_features: dict[str, list[str]] = Field(
        default_factory=dict,
        description="e.g. keyword_hits, synonym_hits, exemplar_hits, exclude_hits",
    )
    classification_version: str = Field(
        ...,
        description="Matches jira_pipeline.classify.versioning.CLASSIFICATION_VERSION for this run.",
    )
