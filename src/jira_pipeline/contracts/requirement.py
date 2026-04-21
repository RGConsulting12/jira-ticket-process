"""Logical requirement entity."""

from __future__ import annotations

from typing import Any

from pydantic import AliasChoices, Field, field_validator

from jira_pipeline.contracts.base import DomainModel


class RequirementSourceRef(DomainModel):
    schema_version: str = Field(default="1.0.0")
    ticket_key: str | None = None
    external_uri: str | None = None
    note: str | None = None


class Requirement(DomainModel):
    schema_version: str = Field(default="1.0.0")
    requirement_id: str
    title: str
    text: str = Field(
        default="",
        validation_alias=AliasChoices("text", "body"),
        description="Primary requirement narrative (alias: body for legacy JSON).",
    )
    source_document: str | None = None
    section: str | None = None
    subsection: str | None = None
    context_window: str | None = Field(
        default=None,
        description="Surrounding text for classifier context (e.g. neighboring paragraphs).",
    )
    keywords: list[str] = Field(default_factory=list)
    source_refs: list[RequirementSourceRef] = Field(default_factory=list)
    provisional_value_stream_ids: list[str] = Field(
        default_factory=list,
        description="Optional hints; authoritative mapping lives in MappingDecision / classification output.",
    )

    @field_validator("text", mode="before")
    @classmethod
    def _coerce_text(cls, v: Any) -> Any:
        return v if v is not None else ""
