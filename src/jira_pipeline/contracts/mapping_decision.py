"""Audit-friendly mapping of a ticket or requirement to value streams."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import Field

from jira_pipeline.contracts.base import DomainModel, utc_now
from jira_pipeline.contracts.enums import MappingMethod, MappingSubjectType, ProvenanceActor


class ProvenanceEntry(DomainModel):
    schema_version: str = Field(default="1.0.0")
    actor: ProvenanceActor
    step: str
    detail: str | None = None
    at: datetime = Field(default_factory=utc_now)


class MappingDecision(DomainModel):
    schema_version: str = Field(default="1.0.0")
    decision_id: str
    subject_type: MappingSubjectType
    subject_id: str
    primary_value_stream_id: str
    secondary_value_stream_ids: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str = ""
    method: MappingMethod
    review_required: bool = False
    provenance: list[ProvenanceEntry] = Field(default_factory=list)
    extras: dict[str, Any] = Field(default_factory=dict)
