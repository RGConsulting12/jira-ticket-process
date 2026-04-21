"""Canonical normalized Jira ticket."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import Field

from jira_pipeline.contracts.base import DomainModel


class IssueLinkRef(DomainModel):
    schema_version: str = Field(default="1.0.0")
    link_type: str
    direction: str = Field(description="outward | inward as reported by Jira")
    target_key: str


class JiraRelationships(DomainModel):
    schema_version: str = Field(default="1.0.0")
    parent_key: str | None = None
    subtask_keys: list[str] = Field(default_factory=list)
    issue_links: list[IssueLinkRef] = Field(default_factory=list)
    epic_key: str | None = Field(
        default=None,
        description="Epic link custom field normalized to issue key when present.",
    )
    value_stream_association_ids: list[str] = Field(
        default_factory=list,
        description="Optional associations from metadata rules (Phase 5+); included in relationship hash.",
    )


class JiraTicketMetadata(DomainModel):
    schema_version: str = Field(default="1.0.0")
    priority: str | None = None
    resolution: str | None = None
    labels: list[str] = Field(default_factory=list)
    components: list[str] = Field(default_factory=list)
    fix_versions: list[str] = Field(default_factory=list)
    status_category: str | None = None
    reporter_display_name: str | None = None
    assignee_display_name: str | None = None
    created: datetime | None = None
    updated: datetime | None = None
    due_date: datetime | None = None
    custom_fields: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional normalized fields from Jira `fields` (non-relationship); e.g. customfield_10001.",
    )


class JiraTicket(DomainModel):
    schema_version: str = Field(default="1.0.0")
    ticket_key: str
    jira_id: str | None = None
    project_key: str
    issue_type: str
    status: str
    summary: str
    description_text: str = Field(
        default="",
        description="Plain text or best-effort extraction from ADF/description.",
    )
    acceptance_criteria_text: str = Field(
        default="",
        description="Plain text from acceptance criteria custom fields / ADF.",
    )
    comments_digest: str = Field(
        default="",
        description="Concatenated recent comment bodies when export includes comment.",
    )
    metadata: JiraTicketMetadata
    relationships: JiraRelationships
    semantic_content_fingerprint: str
    metadata_fingerprint: str
    relationship_fingerprint: str
    raw_source: dict[str, Any] = Field(
        ...,
        description="Full issue object as returned in the export (lineage).",
    )
    normalized_at: datetime
    ingest_run_id: str
