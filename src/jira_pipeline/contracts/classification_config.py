"""Thresholds and weights for requirement classification."""

from __future__ import annotations

from pydantic import Field

from jira_pipeline.contracts.base import DomainModel


class ClassificationConfig(DomainModel):
    schema_version: str = Field(default="1.0.0")
    min_confidence_for_primary: float = Field(
        default=0.45,
        ge=0.0,
        le=1.0,
        description="Minimum normalized top score to assign a primary value stream.",
    )
    min_margin_primary_vs_runner_up: float = Field(
        default=0.08,
        ge=0.0,
        le=1.0,
        description="Required gap between #1 and #2 normalized scores.",
    )
    ambiguous_band: float = Field(
        default=0.04,
        ge=0.0,
        le=1.0,
        description="If gap < this, treat as ambiguous (needs_review).",
    )
    semantic_weight: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Blend weight for optional semantic similarity; 0 = deterministic rules only.",
    )
    keyword_hit_weight: float = Field(default=1.0, ge=0.0)
    synonym_hit_weight: float = Field(default=0.9, ge=0.0)
    include_hit_weight: float = Field(default=0.7, ge=0.0)
    exemplar_phrase_weight: float = Field(default=1.2, ge=0.0)
    exemplar_pattern_weight: float = Field(default=0.8, ge=0.0)
    name_description_weight: float = Field(default=0.35, ge=0.0)
    exclude_penalty_factor: float = Field(
        default=0.15,
        ge=0.0,
        le=1.0,
        description="Multiply rule score by this factor per distinct exclude term matched (compounding).",
    )
    max_secondary_streams: int = Field(default=3, ge=0, le=10)
    secondary_min_score_ratio: float = Field(
        default=0.82,
        ge=0.0,
        le=1.0,
        description="Runner-up normalized score must be >= primary * ratio to be listed as secondary.",
    )
