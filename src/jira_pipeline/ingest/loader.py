"""Load raw issue dicts from Jira JSON export files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class IngestFormatError(ValueError):
    pass


def load_issues_from_export(path: Path) -> list[dict[str, Any]]:
    """Parse a JSON file into a list of Jira issue objects.

    Accepts:
    - a JSON array of issues
    - an object with ``issues`` (Jira search / agile export style)
    - an object with ``values`` (some REST pagination wrappers)
    """
    raw_text = path.read_text(encoding="utf-8")
    try:
        raw = json.loads(raw_text)
    except json.JSONDecodeError as e:
        raise IngestFormatError(f"Invalid JSON in {path}: {e}") from e

    if isinstance(raw, list):
        issues = raw
    elif isinstance(raw, dict):
        if "issues" in raw and isinstance(raw["issues"], list):
            issues = raw["issues"]
        elif "values" in raw and isinstance(raw["values"], list):
            issues = raw["values"]
        else:
            raise IngestFormatError(
                f"{path}: expected top-level list or object with 'issues'/'values' array"
            )
    else:
        raise IngestFormatError(f"{path}: unsupported JSON root type {type(raw)!r}")

    out: list[dict[str, Any]] = []
    for i, item in enumerate(issues):
        if not isinstance(item, dict):
            raise IngestFormatError(f"{path}: issues[{i}] is not an object")
        out.append(item)
    return out
