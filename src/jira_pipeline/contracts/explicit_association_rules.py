"""Configurable metadata → value_stream_id rules for tickets."""

from __future__ import annotations

from typing import Any

from pydantic import Field, model_validator

from jira_pipeline.contracts.base import DomainModel


class LabelContainsRule(DomainModel):
    schema_version: str = Field(default="1.0.0")
    substring: str = Field(description="Case-insensitive substring match on label text.")
    value_stream_id: str


class CustomFieldContainsRule(DomainModel):
    schema_version: str = Field(default="1.0.0")
    field_id: str
    substring: str = Field(description="Case-insensitive match on stringified field value.")
    value_stream_id: str


class ExplicitAssociationRules(DomainModel):
    schema_version: str = Field(default="1.0.0")
    label_exact: dict[str, str] = Field(
        default_factory=dict,
        description="Label → value_stream_id (keys normalized to lowercase).",
    )
    component_exact: dict[str, str] = Field(
        default_factory=dict,
        description="Component name → value_stream_id (keys normalized to lowercase).",
    )
    project_key_exact: dict[str, str] = Field(
        default_factory=dict,
        description="Project key → value_stream_id (keys normalized to lowercase).",
    )
    label_contains: list[LabelContainsRule] = Field(default_factory=list)
    custom_field_contains: list[CustomFieldContainsRule] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def _normalize_exact_map_keys(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        out = dict(data)
        for key in ("label_exact", "component_exact", "project_key_exact"):
            raw = out.get(key)
            if isinstance(raw, dict):
                out[key] = {str(k).lower().strip(): v for k, v in raw.items()}
        return out
