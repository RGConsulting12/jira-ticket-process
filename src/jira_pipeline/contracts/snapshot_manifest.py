"""Manifest for a materialized weekly (or batch) snapshot."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import Field

from jira_pipeline.contracts.base import DomainModel


class TicketIndexEntry(DomainModel):
    schema_version: str = Field(default="1.0.0")
    ticket_key: str
    jira_id: str | None = None
    semantic_content_fingerprint: str
    metadata_fingerprint: str
    relationship_fingerprint: str


class SnapshotManifestStats(DomainModel):
    schema_version: str = Field(default="1.0.0")
    issue_count: int = 0
    skipped_issues: int = 0
    errors: int = 0


class SnapshotManifest(DomainModel):
    schema_version: str = Field(default="1.0.0")
    snapshot_id: str
    captured_at: datetime
    ingest_run_id: str
    source_files: list[str] = Field(default_factory=list)
    tickets: list[TicketIndexEntry] = Field(default_factory=list)
    stats: SnapshotManifestStats = Field(default_factory=SnapshotManifestStats)
    extras: dict[str, Any] = Field(default_factory=dict)
