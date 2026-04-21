"""Load Phase 4–5 artifacts for retrieval."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jira_pipeline.contracts.requirement_classification import RequirementClassification
from jira_pipeline.contracts.ticket_association import TicketValueStreamAssociation


class ArtifactLoadError(ValueError):
    pass


def load_classifications(path: Path) -> list[RequirementClassification]:
    if not path.is_file():
        raise ArtifactLoadError(f"Not a file: {path}")
    raw: Any = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ArtifactLoadError(f"{path}: expected JSON array")
    return [RequirementClassification.model_validate(x) for x in raw]


def load_associations(path: Path) -> list[TicketValueStreamAssociation]:
    if not path.is_file():
        raise ArtifactLoadError(f"Not a file: {path}")
    raw: Any = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ArtifactLoadError(f"{path}: expected JSON array")
    return [TicketValueStreamAssociation.model_validate(x) for x in raw]


def index_associations_by_ticket(rows: list[TicketValueStreamAssociation]) -> dict[str, TicketValueStreamAssociation]:
    out: dict[str, TicketValueStreamAssociation] = {}
    for row in rows:
        out[row.ticket_id] = row
    return out
