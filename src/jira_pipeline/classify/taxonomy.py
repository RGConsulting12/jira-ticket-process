"""Load value stream taxonomy from JSON or YAML."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from jira_pipeline.contracts.value_stream_profile import ValueStreamProfile


class TaxonomyLoadError(ValueError):
    pass


def load_taxonomy(path: Path) -> list[ValueStreamProfile]:
    """Load a list of :class:`ValueStreamProfile` from ``.yaml`` / ``.yml`` / ``.json``."""
    raw_text = path.read_text(encoding="utf-8")
    suffix = path.suffix.lower()
    if suffix in {".yaml", ".yml"}:
        try:
            data = yaml.safe_load(raw_text)
        except yaml.YAMLError as e:
            raise TaxonomyLoadError(f"Invalid YAML in {path}: {e}") from e
    elif suffix == ".json":
        try:
            data = json.loads(raw_text)
        except json.JSONDecodeError as e:
            raise TaxonomyLoadError(f"Invalid JSON in {path}: {e}") from e
    else:
        raise TaxonomyLoadError(f"Unsupported taxonomy format: {suffix} (use .json, .yaml, .yml)")

    if isinstance(data, dict) and "value_streams" in data:
        items = data["value_streams"]
    elif isinstance(data, list):
        items = data
    else:
        raise TaxonomyLoadError(f"{path}: expected a list or object with 'value_streams' array")

    if not isinstance(items, list):
        raise TaxonomyLoadError(f"{path}: taxonomy root must be a list")

    profiles: list[ValueStreamProfile] = []
    for i, item in enumerate(items):
        if not isinstance(item, dict):
            raise TaxonomyLoadError(f"{path}: item {i} is not an object")
        profiles.append(ValueStreamProfile.model_validate(_coerce_legacy(item)))
    return profiles


def _coerce_legacy(item: dict[str, Any]) -> dict[str, Any]:
    """Map legacy ValueStream-shaped dicts to ValueStreamProfile fields."""
    out = dict(item)
    if "mission" in out and "business_goal" not in out:
        out.setdefault("business_goal", out.get("mission") or "")
    out.pop("mission", None)
    ex = list(out.get("excludes") or [])
    for x in out.get("anti_keywords") or []:
        if x not in ex:
            ex.append(x)
    out.pop("anti_keywords", None)
    if ex:
        out["excludes"] = ex
    return out
