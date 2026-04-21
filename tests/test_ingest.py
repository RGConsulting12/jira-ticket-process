"""Ingestion and normalization tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from jira_pipeline.ingest.loader import IngestFormatError, load_issues_from_export
from jira_pipeline.ingest.normalize import normalize_issue
from jira_pipeline.ingest.batch import run_ingest

FIXTURE_EXPORT = Path(__file__).resolve().parent.parent / "fixtures" / "jira" / "sample_export.json"


def test_load_issues_wrapper() -> None:
    issues = load_issues_from_export(FIXTURE_EXPORT)
    assert len(issues) == 2
    assert issues[0]["key"] == "DEMO-101"


def test_load_issues_array(tmp_path: Path) -> None:
    p = tmp_path / "raw.json"
    p.write_text(json.dumps([{"key": "X-1", "fields": {}}]), encoding="utf-8")
    issues = load_issues_from_export(p)
    assert len(issues) == 1


def test_load_issues_bad_root(tmp_path: Path) -> None:
    p = tmp_path / "bad.json"
    p.write_text('{"foo": 1}', encoding="utf-8")
    with pytest.raises(IngestFormatError):
        load_issues_from_export(p)


def test_normalize_story_epic_link() -> None:
    issues = load_issues_from_export(FIXTURE_EXPORT)
    t = normalize_issue(issues[0], ingest_run_id="t1")
    assert t.ticket_key == "DEMO-101"
    assert "As an analyst" in t.description_text
    assert t.relationships.epic_key == "DEMO-50"
    assert "customfield_10042" in t.metadata.custom_fields
    assert len(t.semantic_content_fingerprint) == 64


def test_normalize_parent_subtask() -> None:
    issues = load_issues_from_export(FIXTURE_EXPORT)
    t = normalize_issue(issues[1], ingest_run_id="t1")
    assert t.ticket_key == "DEMO-102"
    assert t.relationships.parent_key == "DEMO-101"
    assert "plain text" in t.description_text.lower()


def test_batch_writes_manifest_and_tickets(tmp_path: Path) -> None:
    out = tmp_path / "out"
    res = run_ingest(input_path=FIXTURE_EXPORT, output_dir=out, ingest_run_id="batch1")
    assert len(res.tickets) == 2
    assert not res.errors
    assert (out / "manifest.json").is_file()
    assert (out / "tickets" / "DEMO-101.json").is_file()
    man = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert man["snapshot_id"] == "snap-batch1"
    assert man["stats"]["issue_count"] == 2
