"""Value stream profile (classification target)."""

from __future__ import annotations

from pydantic import Field

from jira_pipeline.contracts.base import DomainModel


class ValueStream(DomainModel):
    schema_version: str = Field(default="1.0.0")
    value_stream_id: str
    name: str
    mission: str = ""
    keywords: list[str] = Field(default_factory=list)
    anti_keywords: list[str] = Field(default_factory=list)
    owners: list[str] = Field(default_factory=list)
    source_system_refs: list[str] = Field(
        default_factory=list,
        description="Optional URIs or IDs in EA tools.",
    )
