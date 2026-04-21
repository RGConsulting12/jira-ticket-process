"""Persisted pipeline cursor and run history."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import Field

from jira_pipeline.contracts.base import DomainModel, utc_now
from jira_pipeline.versioning import NORMALIZATION_VERSION


class RunRecord(DomainModel):
    schema_version: str = Field(default="1.0.0")
    run_id: str
    started_at: datetime
    finished_at: datetime | None = None
    command: str
    status: str = Field(description="success | failed | partial")
    snapshot_id: str | None = None
    message: str | None = None
    artifact_paths: list[str] = Field(default_factory=list)


class ProcessingState(DomainModel):
    schema_version: str = Field(default="1.0.0")
    updated_at: datetime = Field(default_factory=utc_now)
    normalization_version: str = Field(
        default=NORMALIZATION_VERSION,
        description="Last compare/ingest using this normalization version constant.",
    )
    last_successful_snapshot_id: str | None = None
    last_ingest_run_id: str | None = None
    embedding_model_id: str | None = Field(
        default=None,
        description="Set when embeddings are introduced; None in Phase 1–2.",
    )
    index_revision: int = 0
    pending_change_ids: list[str] = Field(default_factory=list)
    run_history: list[RunRecord] = Field(default_factory=list)
    extras: dict[str, Any] = Field(default_factory=dict)
