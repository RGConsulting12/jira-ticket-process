"""Shared contract base."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class DomainModel(BaseModel):
    """Base for versioned pipeline entities (not agent-skills runtime plans)."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=False,
        validate_assignment=True,
    )

    schema_version: str = Field(
        ...,
        description="Semver for this entity's JSON shape within the jira-pipeline domain.",
    )


def export_json_schema(model: type[BaseModel], *, title: str | None = None) -> dict[str, Any]:
    """Emit JSON Schema (draft 2020-12) for a Pydantic model."""
    s = model.model_json_schema(mode="serialization")
    if title:
        s["title"] = title
    return s
