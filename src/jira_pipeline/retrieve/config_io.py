"""Load RetrievalConfig from YAML/JSON."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from jira_pipeline.contracts.retrieval_config import RetrievalConfig


class RetrievalConfigLoadError(ValueError):
    pass


def load_retrieval_config(path: Path | None) -> RetrievalConfig:
    if path is None or not path.is_file():
        return RetrievalConfig()
    text = path.read_text(encoding="utf-8")
    suffix = path.suffix.lower()
    if suffix in {".yaml", ".yml"}:
        try:
            raw = yaml.safe_load(text)
        except yaml.YAMLError as e:
            raise RetrievalConfigLoadError(f"Invalid YAML in {path}: {e}") from e
    elif suffix == ".json":
        try:
            raw = json.loads(text)
        except json.JSONDecodeError as e:
            raise RetrievalConfigLoadError(f"Invalid JSON in {path}: {e}") from e
    else:
        raise RetrievalConfigLoadError(f"Unsupported config format: {suffix}")
    if not isinstance(raw, dict):
        raise RetrievalConfigLoadError(f"{path}: root must be an object")
    return RetrievalConfig.model_validate(raw)
