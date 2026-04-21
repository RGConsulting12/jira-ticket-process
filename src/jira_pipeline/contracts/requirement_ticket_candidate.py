"""Ranked requirement ↔ ticket candidate (Phase 6 retrieval)."""

from __future__ import annotations

from typing import Any

from pydantic import Field

from jira_pipeline.contracts.base import DomainModel


class RequirementTicketCandidate(DomainModel):
    schema_version: str = Field(default="1.0.0")
    requirement_id: str
    ticket_id: str
    value_stream_id: str = Field(description="Value stream used to scope this candidate.")
    rank: int = Field(ge=1)
    score: float = Field(ge=0.0, le=1.0, description="Final score after freshness multipliers.")
    keyword_overlap: float = Field(default=0.0, ge=0.0, le=1.0)
    taxonomy_alignment: float = Field(default=0.0, ge=0.0, le=1.0)
    association_strength: float = Field(default=0.0, ge=0.0, le=1.0)
    semantic_similarity: float | None = Field(
        None,
        ge=0.0,
        le=1.0,
        description="Set when semantic_weight > 0 in RetrievalConfig.",
    )
    base_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Score before freshness multipliers (for audit).",
    )
    freshness_multiplier: float = Field(default=1.0, ge=0.0, le=1.0)
    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Heuristic confidence; mirrors score for ranked retrieval.",
    )
    freshness_status: str = Field(
        default="unknown",
        description="active | absent_from_export | unknown (no state) | missing_ticket_json",
    )
    last_seen_snapshot_id: str | None = None
    rationale: str = ""
    matched_features: dict[str, list[str]] = Field(default_factory=dict)
    extras: dict[str, Any] = Field(default_factory=dict)
