"""Ticket → value stream association output (Phase 5)."""

from __future__ import annotations

from typing import Any

from pydantic import Field

from jira_pipeline.contracts.base import DomainModel
from jira_pipeline.contracts.enums import AssociationSource
from jira_pipeline.contracts.requirement_classification import CandidateValueStreamScore


class TicketValueStreamAssociation(DomainModel):
    schema_version: str = Field(default="1.0.0")
    association_id: str
    ticket_id: str = Field(description="Jira issue key (same as JiraTicket.ticket_key).")
    explicit_value_streams: list[str] = Field(
        default_factory=list,
        description="From metadata rules or relationship hints.",
    )
    inferred_value_streams: list[str] = Field(
        default_factory=list,
        description="Top inferred streams with positive blended score.",
    )
    primary_value_stream: str | None = None
    candidate_value_streams: list[CandidateValueStreamScore] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    needs_review: bool = False
    rationale: str = ""
    association_source: AssociationSource
    association_version: str = Field(
        ...,
        description="jira_pipeline.associate.versioning.ASSOCIATION_VERSION",
    )
    matched_explicit: dict[str, list[str]] = Field(
        default_factory=dict,
        description="Audit trail for explicit rule hits (e.g. label_exact, project).",
    )
    inferred_matched_features: dict[str, list[str]] = Field(
        default_factory=dict,
        description="Feature hits for the top inferred profile (when applicable).",
    )
    extras: dict[str, Any] = Field(default_factory=dict)
