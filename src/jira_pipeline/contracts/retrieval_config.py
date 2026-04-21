"""Weights and limits for requirement → ticket retrieval (Phase 6)."""

from __future__ import annotations

from pydantic import Field

from jira_pipeline.contracts.base import DomainModel


class RetrievalConfig(DomainModel):
    schema_version: str = Field(default="1.0.0")
    include_secondary_streams: bool = Field(
        default=True,
        description="Also retrieve against RequirementClassification.secondary_value_streams.",
    )
    max_secondary_streams_for_scope: int = Field(default=10, ge=0, le=50)
    top_k_candidates: int = Field(default=25, ge=1, le=200)
    semantic_weight: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Blend weight for bag-of-words cosine between requirement and ticket corpora.",
    )
    weight_keyword_jaccard: float = Field(default=0.35, ge=0.0, le=1.0)
    weight_taxonomy_alignment: float = Field(default=0.35, ge=0.0, le=1.0)
    weight_association: float = Field(default=0.30, ge=0.0, le=1.0)
    absent_ticket_score_factor: float = Field(
        default=0.72,
        ge=0.0,
        le=1.0,
        description="Multiply score when ticket JSON is missing but association exists.",
    )
    unknown_state_score_factor: float = Field(
        default=0.96,
        ge=0.0,
        le=1.0,
        description="Multiply score when no TicketProcessingState exists for the ticket.",
    )
    stale_snapshot_factor: float = Field(
        default=0.92,
        ge=0.0,
        le=1.0,
        description="Multiply score when last_seen_snapshot_id != global last_successful_snapshot_id.",
    )
    absent_freshness_status_factor: float = Field(
        default=0.78,
        ge=0.0,
        le=1.0,
        description="Extra multiplier when TicketProcessingState.freshness_status == absent_from_export.",
    )
