"""Analyst-facing evidence bundle (retrieval + Phase 6 packets)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import Field

from jira_pipeline.contracts.base import DomainModel, utc_now
from jira_pipeline.contracts.requirement_ticket_candidate import RequirementTicketCandidate


class EvidenceFreshness(DomainModel):
    schema_version: str = Field(default="1.0.0")
    snapshot_ids: list[str] = Field(default_factory=list)
    generated_at: datetime
    ingest_run_ids: list[str] = Field(default_factory=list)


class EvidenceFreshnessSummary(DomainModel):
    """Aggregated ticket state signals referenced by ranked candidates in this packet."""

    schema_version: str = Field(default="1.0.0")
    tickets_active: int = Field(default=0, ge=0)
    tickets_absent_state: int = Field(default=0, ge=0, description="State marked absent_from_export.")
    tickets_unknown_state: int = Field(default=0, ge=0)
    tickets_stale_snapshot: int = Field(default=0, ge=0)
    tickets_missing_json: int = Field(default=0, ge=0)
    reference_snapshot_id: str | None = Field(
        default=None,
        description="ProcessingState.last_successful_snapshot_id when available.",
    )


class EvidenceRequirementSummary(DomainModel):
    schema_version: str = Field(default="1.0.0")
    requirement_id: str
    title: str = ""
    text_preview: str = Field(default="", description="Truncated narrative for analyst context.")


class EvidenceLineage(DomainModel):
    schema_version: str = Field(default="1.0.0")
    source_export_paths: list[str] = Field(default_factory=list)
    content_hashes: dict[str, str] = Field(
        default_factory=dict,
        description="e.g. ticket_key -> semantic fingerprint at generation time.",
    )


class CandidateTicket(DomainModel):
    schema_version: str = Field(default="1.0.0")
    ticket_key: str
    score: float = 0.0
    excerpt: str = ""
    match_reasons: list[str] = Field(default_factory=list)


class EvidencePacket(DomainModel):
    schema_version: str = Field(default="1.0.0")
    packet_id: str
    requirement_id: str
    value_stream_scope: list[str] = Field(default_factory=list)
    candidate_tickets: list[CandidateTicket] = Field(
        default_factory=list,
        description="Legacy shape; Phase 6 uses ranked_candidates.",
    )
    ranked_candidates: list[RequirementTicketCandidate] = Field(default_factory=list)
    candidate_count: int = Field(default=0, ge=0)
    requirement_summary: EvidenceRequirementSummary | None = None
    packet_version: str = Field(
        default="1",
        description="Logical version of retrieval merge/ranking (retrieve.versioning).",
    )
    generated_at: datetime = Field(default_factory=utc_now)
    freshness_summary: EvidenceFreshnessSummary = Field(default_factory=EvidenceFreshnessSummary)
    freshness: EvidenceFreshness
    lineage: EvidenceLineage
    markdown_render_path: str | None = None
    extras: dict[str, Any] = Field(default_factory=dict)
