"""Load explicit association rules from JSON or YAML."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from jira_pipeline.contracts.explicit_association_rules import ExplicitAssociationRules


class RulesLoadError(ValueError):
    pass


def load_explicit_rules(path: Path | None) -> ExplicitAssociationRules:
    if path is None or not path.is_file():
        return ExplicitAssociationRules(schema_version="1.0.0")
    text = path.read_text(encoding="utf-8")
    suffix = path.suffix.lower()
    if suffix in {".yaml", ".yml"}:
        try:
            raw = yaml.safe_load(text)
        except yaml.YAMLError as e:
            raise RulesLoadError(f"Invalid YAML in {path}: {e}") from e
    elif suffix == ".json":
        try:
            raw = json.loads(text)
        except json.JSONDecodeError as e:
            raise RulesLoadError(f"Invalid JSON in {path}: {e}") from e
    else:
        raise RulesLoadError(f"Unsupported rules format: {suffix}")
    if not isinstance(raw, dict):
        raise RulesLoadError(f"{path}: rules root must be an object")
    return ExplicitAssociationRules.model_validate(raw)
