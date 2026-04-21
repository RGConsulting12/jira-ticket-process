"""Per-ticket persisted processing state for incremental runs."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import Field

from jira_pipeline.contracts.base import DomainModel, utc_now


class TicketProcessingState(DomainModel):
    """Snapshot of what the pipeline last processed for one ticket."""

    schema_version: str = Field(default="1.0.0")
    ticket_key: str = Field(description="Jira issue key (stable id for this record).")
    jira_id: str | None = None
    last_seen_snapshot_id: str
    semantic_hash: str
    metadata_hash: str
    relationship_hash: str
    last_processed_at: datetime = Field(default_factory=utc_now)
    normalization_version: str = Field(
        ...,
        description="Must match jira_pipeline.versioning.NORMALIZATION_VERSION used when hashes were produced.",
    )
    freshness_status: str = Field(
        default="active",
        description="active | absent_from_export",
    )
    last_ingest_run_id: str | None = None
    extras: dict[str, Any] = Field(default_factory=dict)
