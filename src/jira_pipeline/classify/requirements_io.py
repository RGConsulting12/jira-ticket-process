"""Load requirement fixtures from JSON."""

from __future__ import annotations

import json
from pathlib import Path

from jira_pipeline.contracts.requirement import Requirement


class RequirementsLoadError(ValueError):
    pass


def load_requirements(path: Path) -> list[Requirement]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, dict) and "requirements" in raw:
        items = raw["requirements"]
    elif isinstance(raw, list):
        items = raw
    else:
        raise RequirementsLoadError(f"{path}: expected list or {{'requirements': [...]}}")

    if not isinstance(items, list):
        raise RequirementsLoadError(f"{path}: requirements must be a list")

    out: list[Requirement] = []
    for i, item in enumerate(items):
        if not isinstance(item, dict):
            raise RequirementsLoadError(f"{path}: item {i} is not an object")
        out.append(Requirement.model_validate(item))
    return out
