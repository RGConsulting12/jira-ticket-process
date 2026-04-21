"""Per-ticket (or entity) change between snapshots."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import Field

from jira_pipeline.contracts.base import DomainModel, utc_now
from jira_pipeline.contracts.enums import ChangeType, DownstreamAction


class ChangeRecord(DomainModel):
    schema_version: str = Field(default="1.0.0")
    change_id: str
    snapshot_id_from: str | None = Field(None, description="None when first snapshot.")
    snapshot_id_to: str
    ticket_key: str
    primary_change_type: ChangeType
    change_types: list[ChangeType] = Field(
        default_factory=list,
        description="Detailed flags; primary_change_type is the rolled-up category.",
    )
    semantic_changed: bool = False
    metadata_changed: bool = False
    relationship_changed: bool = False
    semantic_before: str | None = None
    semantic_after: str | None = None
    metadata_before: str | None = None
    metadata_after: str | None = None
    relationship_before: str | None = None
    relationship_after: str | None = None
    summary: str = ""
    planned_downstream_actions: list[DownstreamAction] = Field(default_factory=list)
    """Structured actions for later phases (Phase 3 records only)."""
    recommended_actions: list[str] = Field(
        default_factory=list,
        description="Human-readable echo of planned actions; deprecated in favor of planned_downstream_actions.",
    )
    detected_at: datetime = Field(default_factory=utc_now)
    extras: dict[str, Any] = Field(default_factory=dict)
