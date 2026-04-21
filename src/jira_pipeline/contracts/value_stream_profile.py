"""Canonical value stream taxonomy profile (Phase 4)."""

from __future__ import annotations

from pydantic import Field

from jira_pipeline.contracts.base import DomainModel


class ValueStreamProfile(DomainModel):
    """Structured value stream definition for requirement classification."""

    schema_version: str = Field(default="1.0.0")
    value_stream_id: str
    name: str
    description: str = ""
    business_goal: str = ""
    includes: list[str] = Field(
        default_factory=list,
        description="Bullet concepts included in this stream (used for rule matching).",
    )
    excludes: list[str] = Field(
        default_factory=list,
        description="Concepts that should suppress a match when present in requirement text.",
    )
    keywords: list[str] = Field(default_factory=list)
    synonyms: list[str] = Field(default_factory=list)
    exemplar_requirement_phrases: list[str] = Field(default_factory=list)
    exemplar_ticket_patterns: list[str] = Field(
        default_factory=list,
        description="Patterns for ticket summaries/keys: substring match, or simple glob (* → .*).",
    )
