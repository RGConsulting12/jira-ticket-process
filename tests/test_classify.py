"""Phase 4 requirement classification."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from jira_pipeline.classify.artifacts import write_classification_artifacts
from jira_pipeline.classify.requirements_io import RequirementsLoadError, load_requirements
from jira_pipeline.classify.service import classify_requirement, load_classification_config
from jira_pipeline.classify.taxonomy import TaxonomyLoadError, load_taxonomy
from jira_pipeline.contracts.classification_config import ClassificationConfig
from jira_pipeline.contracts.requirement import Requirement
from jira_pipeline.contracts.requirement_classification import RequirementClassification
from jira_pipeline.contracts.value_stream_profile import ValueStreamProfile

ROOT = Path(__file__).resolve().parent.parent
TAX = ROOT / "config" / "value_streams" / "taxonomy.yaml"
REQS = ROOT / "fixtures" / "requirements" / "sample_requirements.json"
STRICT = ROOT / "fixtures" / "classification" / "strict_review.yaml"


def test_taxonomy_load_yaml() -> None:
    profiles = load_taxonomy(TAX)
    assert len(profiles) == 3
    ids = {p.value_stream_id for p in profiles}
    assert ids == {"vs-platform", "vs-data", "vs-experience"}


def test_taxonomy_legacy_mission_coercion(tmp_path: Path) -> None:
    p = tmp_path / "t.json"
    p.write_text(
        json.dumps(
            [{"value_stream_id": "vs-x", "name": "X", "mission": "goal", "keywords": ["k"]}]
        ),
        encoding="utf-8",
    )
    profs = load_taxonomy(p)
    assert profs[0].business_goal == "goal"


def test_taxonomy_bad_root(tmp_path: Path) -> None:
    p = tmp_path / "bad.yaml"
    p.write_text("foo: 1", encoding="utf-8")
    with pytest.raises(TaxonomyLoadError):
        load_taxonomy(p)


def test_requirement_body_alias() -> None:
    r = Requirement.model_validate(
        {"requirement_id": "r1", "title": "t", "body": "hello", "schema_version": "1.0.0"}
    )
    assert r.text == "hello"


def test_clear_single_stream() -> None:
    profiles = load_taxonomy(TAX)
    reqs = load_requirements(REQS)
    clear = next(r for r in reqs if r.requirement_id == "req-clear-platform")
    out = classify_requirement(clear, profiles, ClassificationConfig())
    assert out.primary_value_stream == "vs-platform"
    assert not out.needs_review
    assert out.candidate_value_streams[0].value_stream_id == "vs-platform"


def test_ambiguous_multi_stream() -> None:
    profiles = load_taxonomy(TAX)
    reqs = load_requirements(REQS)
    amb = next(r for r in reqs if r.requirement_id == "req-ambiguous")
    out = classify_requirement(amb, profiles, ClassificationConfig())
    assert out.needs_review or out.primary_value_stream is None or len(out.candidate_value_streams) >= 2


def test_data_stream_clear() -> None:
    profiles = load_taxonomy(TAX)
    reqs = load_requirements(REQS)
    data = next(r for r in reqs if r.requirement_id == "req-data-only")
    out = classify_requirement(data, profiles, ClassificationConfig())
    assert out.primary_value_stream == "vs-data"


def test_tied_top_scores_need_review() -> None:
    """Equal combined scores → zero margin → review and no primary."""
    p1 = ValueStreamProfile(
        schema_version="1.0.0",
        value_stream_id="a",
        name="A",
        keywords=["foo"],
    )
    p2 = ValueStreamProfile(
        schema_version="1.0.0",
        value_stream_id="b",
        name="B",
        keywords=["foo"],
    )
    req = Requirement(
        schema_version="1.0.0",
        requirement_id="r-tie",
        title="t",
        text="foo",
    )
    out = classify_requirement(req, [p1, p2], ClassificationConfig())
    assert out.needs_review
    assert out.primary_value_stream is None


def test_strict_thresholds_load_from_yaml() -> None:
    cfg = load_classification_config(STRICT)
    assert isinstance(cfg, ClassificationConfig)
    assert cfg.semantic_weight == 0.0


def test_semantic_weight_override_changes_scores() -> None:
    profiles = load_taxonomy(TAX)
    reqs = load_requirements(REQS)
    data = next(r for r in reqs if r.requirement_id == "req-data-only")
    a = classify_requirement(data, profiles, ClassificationConfig(semantic_weight=0.0))
    b = classify_requirement(data, profiles, ClassificationConfig(semantic_weight=0.5))
    assert a.candidate_value_streams[0].semantic_score is None
    assert b.candidate_value_streams[0].semantic_score is not None


def test_requirements_load_errors(tmp_path: Path) -> None:
    p = tmp_path / "x.json"
    p.write_text("{}", encoding="utf-8")
    with pytest.raises(RequirementsLoadError):
        load_requirements(p)


def test_write_artifacts_roundtrip(tmp_path: Path) -> None:
    profiles = load_taxonomy(TAX)
    r = load_requirements(REQS)[0]
    out = classify_requirement(r, profiles, ClassificationConfig())
    write_classification_artifacts(tmp_path, [out])
    raw = json.loads((tmp_path / "classifications.json").read_text(encoding="utf-8"))
    RequirementClassification.model_validate(raw[0])


def test_classification_config_yaml_roundtrip(tmp_path: Path) -> None:
    cfg = ClassificationConfig(min_confidence_for_primary=0.5)
    p = tmp_path / "c.yaml"
    p.write_text(yaml.dump(cfg.model_dump(mode="json")), encoding="utf-8")
    loaded = load_classification_config(p)
    assert loaded.min_confidence_for_primary == 0.5
