"""Phase 3 change detection and state persistence."""

from __future__ import annotations

import json
from pathlib import Path

from jira_pipeline.change_detection.compare import compare_snapshots
from jira_pipeline.contracts.enums import ChangeType, DownstreamAction
from jira_pipeline.detect.run import run_detect
from jira_pipeline.ingest.normalize import normalize_issue
from jira_pipeline.ingest.loader import load_issues_from_export
from jira_pipeline.state.store import load_ticket_states, save_ticket_states
from jira_pipeline.versioning import NORMALIZATION_VERSION

FIX = Path(__file__).resolve().parent.parent / "fixtures" / "jira"
W1 = FIX / "export_w1.json"
W2 = FIX / "export_w2.json"
W2_META = FIX / "export_w2_meta_only.json"
W2_RM = FIX / "export_w2_removed.json"


def _issue(key: str, summary: str, **kwargs: str) -> dict:
    return {
        "key": key,
        "id": "99",
        "fields": {
            "summary": summary,
            "description": kwargs.get("desc", ""),
            "issuetype": {"name": "Story"},
            "status": {"name": kwargs.get("status", "Open"), "statusCategory": {"name": "To Do"}},
            "project": {"key": "T"},
            "labels": [],
            "components": [],
            "fixVersions": [],
            "created": "2026-04-01T10:00:00.000+0000",
            "updated": "2026-04-01T10:00:00.000+0000",
        },
    }


def test_hash_stability() -> None:
    raw = load_issues_from_export(W1)[0]
    a = normalize_issue(raw, ingest_run_id="r1")
    b = normalize_issue(raw, ingest_run_id="r2")
    assert a.semantic_content_fingerprint == b.semantic_content_fingerprint
    assert a.metadata_fingerprint == b.metadata_fingerprint
    assert a.relationship_fingerprint == b.relationship_fingerprint


def test_compare_unchanged(tmp_path: Path) -> None:
    tickets = [normalize_issue(load_issues_from_export(W1)[0], ingest_run_id="a")]
    prior = load_ticket_states(tmp_path)
    changes, updated, summary = compare_snapshots(
        prior_by_key=prior,
        current_tickets=tickets,
        snapshot_id_from="s0",
        snapshot_id_to="s1",
        ingest_run_id="run",
        normalization_version=NORMALIZATION_VERSION,
    )
    assert len(changes) == 1
    assert changes[0].primary_change_type == ChangeType.NEW
    save_ticket_states(tmp_path, updated)

    tickets2 = [normalize_issue(load_issues_from_export(W1)[0], ingest_run_id="b")]
    prior2 = load_ticket_states(tmp_path)
    changes2, _, summ2 = compare_snapshots(
        prior_by_key=prior2,
        current_tickets=tickets2,
        snapshot_id_from="s1",
        snapshot_id_to="s2",
        ingest_run_id="run2",
        normalization_version=NORMALIZATION_VERSION,
    )
    assert summ2.unchanged == 1
    assert changes2[0].primary_change_type == ChangeType.UNCHANGED
    assert changes2[0].planned_downstream_actions == [DownstreamAction.LAST_SEEN_ONLY]


def test_semantic_only_change() -> None:
    t1 = normalize_issue(_issue("X-1", "one"), ingest_run_id="r")
    t2 = normalize_issue(_issue("X-1", "two"), ingest_run_id="r")
    from jira_pipeline.contracts.ticket_processing_state import TicketProcessingState

    prior = {
        "X-1": TicketProcessingState(
            schema_version="1.0.0",
            ticket_key="X-1",
            last_seen_snapshot_id="a",
            semantic_hash=t1.semantic_content_fingerprint,
            metadata_hash=t1.metadata_fingerprint,
            relationship_hash=t1.relationship_fingerprint,
            normalization_version=NORMALIZATION_VERSION,
        )
    }
    changes, _, s = compare_snapshots(
        prior_by_key=prior,
        current_tickets=[t2],
        snapshot_id_from="a",
        snapshot_id_to="b",
        ingest_run_id="r",
        normalization_version=NORMALIZATION_VERSION,
    )
    assert s.semantic_changed == 1
    assert changes[0].primary_change_type == ChangeType.SEMANTIC_CHANGED
    assert DownstreamAction.RE_EMBED_REINDEX in changes[0].planned_downstream_actions


def test_metadata_only_change() -> None:
    t1 = normalize_issue(_issue("X-1", "same", status="Open"), ingest_run_id="r")
    t2 = normalize_issue(_issue("X-1", "same", status="Done"), ingest_run_id="r")
    from jira_pipeline.contracts.ticket_processing_state import TicketProcessingState

    prior = {
        "X-1": TicketProcessingState(
            schema_version="1.0.0",
            ticket_key="X-1",
            last_seen_snapshot_id="a",
            semantic_hash=t1.semantic_content_fingerprint,
            metadata_hash=t1.metadata_fingerprint,
            relationship_hash=t1.relationship_fingerprint,
            normalization_version=NORMALIZATION_VERSION,
        )
    }
    changes, _, s = compare_snapshots(
        prior_by_key=prior,
        current_tickets=[t2],
        snapshot_id_from="a",
        snapshot_id_to="b",
        ingest_run_id="r",
        normalization_version=NORMALIZATION_VERSION,
    )
    assert s.metadata_changed == 1
    assert changes[0].primary_change_type == ChangeType.METADATA_CHANGED


def test_relationship_change_parent() -> None:
    base = _issue("X-1", "same")
    t1 = normalize_issue(base, ingest_run_id="r")
    base2 = dict(base)
    base2["fields"] = dict(base["fields"])
    base2["fields"]["parent"] = {"key": "X-0", "fields": {"issuetype": {"name": "Story"}}}
    t2 = normalize_issue(base2, ingest_run_id="r")
    from jira_pipeline.contracts.ticket_processing_state import TicketProcessingState

    prior = {
        "X-1": TicketProcessingState(
            schema_version="1.0.0",
            ticket_key="X-1",
            last_seen_snapshot_id="a",
            semantic_hash=t1.semantic_content_fingerprint,
            metadata_hash=t1.metadata_fingerprint,
            relationship_hash=t1.relationship_fingerprint,
            normalization_version=NORMALIZATION_VERSION,
        )
    }
    changes, _, s = compare_snapshots(
        prior_by_key=prior,
        current_tickets=[t2],
        snapshot_id_from="a",
        snapshot_id_to="b",
        ingest_run_id="r",
        normalization_version=NORMALIZATION_VERSION,
    )
    assert s.relationship_changed == 1
    assert changes[0].primary_change_type == ChangeType.RELATIONSHIP_CHANGED


def test_multi_change() -> None:
    t1 = normalize_issue(_issue("X-1", "a", status="Open"), ingest_run_id="r")
    t2 = normalize_issue(_issue("X-1", "b", status="Done"), ingest_run_id="r")
    from jira_pipeline.contracts.ticket_processing_state import TicketProcessingState

    prior = {
        "X-1": TicketProcessingState(
            schema_version="1.0.0",
            ticket_key="X-1",
            last_seen_snapshot_id="a",
            semantic_hash=t1.semantic_content_fingerprint,
            metadata_hash=t1.metadata_fingerprint,
            relationship_hash=t1.relationship_fingerprint,
            normalization_version=NORMALIZATION_VERSION,
        )
    }
    changes, _, s = compare_snapshots(
        prior_by_key=prior,
        current_tickets=[t2],
        snapshot_id_from="a",
        snapshot_id_to="b",
        ingest_run_id="r",
        normalization_version=NORMALIZATION_VERSION,
    )
    assert s.multi_changed == 1
    assert changes[0].primary_change_type == ChangeType.MULTI_CHANGED
    assert {DownstreamAction.RE_EMBED_REINDEX, DownstreamAction.UPDATE_REPORT_FILTERS} <= set(
        changes[0].planned_downstream_actions
    )


def test_normalization_version_mismatch() -> None:
    t = normalize_issue(_issue("X-1", "x"), ingest_run_id="r")
    from jira_pipeline.contracts.ticket_processing_state import TicketProcessingState

    prior = {
        "X-1": TicketProcessingState(
            schema_version="1.0.0",
            ticket_key="X-1",
            last_seen_snapshot_id="a",
            semantic_hash=t.semantic_content_fingerprint,
            metadata_hash=t.metadata_fingerprint,
            relationship_hash=t.relationship_fingerprint,
            normalization_version="1",
        )
    }
    changes, _, s = compare_snapshots(
        prior_by_key=prior,
        current_tickets=[t],
        snapshot_id_from="a",
        snapshot_id_to="b",
        ingest_run_id="r",
        normalization_version=NORMALIZATION_VERSION,
    )
    assert s.normalization_mismatch == 1
    assert changes[0].primary_change_type == ChangeType.NORMALIZATION_VERSION_MISMATCH


def test_removed_ticket() -> None:
    t1 = normalize_issue(load_issues_from_export(W1)[0], ingest_run_id="r")
    t2 = normalize_issue(load_issues_from_export(W1)[1], ingest_run_id="r")
    from jira_pipeline.contracts.ticket_processing_state import TicketProcessingState

    prior = {
        "CHG-1": TicketProcessingState(
            schema_version="1.0.0",
            ticket_key="CHG-1",
            last_seen_snapshot_id="a",
            semantic_hash=t1.semantic_content_fingerprint,
            metadata_hash=t1.metadata_fingerprint,
            relationship_hash=t1.relationship_fingerprint,
            normalization_version=NORMALIZATION_VERSION,
            freshness_status="active",
        ),
        "CHG-2": TicketProcessingState(
            schema_version="1.0.0",
            ticket_key="CHG-2",
            last_seen_snapshot_id="a",
            semantic_hash=t2.semantic_content_fingerprint,
            metadata_hash=t2.metadata_fingerprint,
            relationship_hash=t2.relationship_fingerprint,
            normalization_version=NORMALIZATION_VERSION,
            freshness_status="active",
        ),
    }
    only_one = [normalize_issue(load_issues_from_export(W2_RM)[0], ingest_run_id="r")]
    changes, updated, s = compare_snapshots(
        prior_by_key=prior,
        current_tickets=only_one,
        snapshot_id_from="a",
        snapshot_id_to="b",
        ingest_run_id="r",
        normalization_version=NORMALIZATION_VERSION,
    )
    assert s.removed == 1
    by_key = {c.ticket_key: c for c in changes}
    assert by_key["CHG-2"].primary_change_type == ChangeType.REMOVED
    assert updated["CHG-2"].freshness_status == "absent_from_export"


def test_run_detect_end_to_end(tmp_path: Path) -> None:
    state = tmp_path / "state"
    out1 = tmp_path / "run1"
    out2 = tmp_path / "run2"
    run_detect(input_path=W1, output_dir=out1, state_dir=state, ingest_run_id="r1", snapshot_id="snap1")
    st = load_ticket_states(state)
    assert "CHG-1" in st
    assert st["CHG-1"].last_seen_snapshot_id == "snap1"

    run_detect(input_path=W2_META, output_dir=out2, state_dir=state, ingest_run_id="r2", snapshot_id="snap2")
    changes = json.loads((out2 / "changes.json").read_text(encoding="utf-8"))
    by_key = {c["ticket_key"]: c for c in changes}
    assert by_key["CHG-1"]["primary_change_type"] == "metadata_changed"
    assert by_key["CHG-2"]["primary_change_type"] == "unchanged"
    st2 = load_ticket_states(state)
    assert st2["CHG-1"].last_seen_snapshot_id == "snap2"


def test_rerun_idempotent_compare(tmp_path: Path) -> None:
    """Second identical detect produces all unchanged except version lines in files."""
    state = tmp_path / "state"
    out = tmp_path / "run"
    run_detect(input_path=W1, output_dir=out / "a", state_dir=state, snapshot_id="s1", ingest_run_id="a")
    run_detect(input_path=W1, output_dir=out / "b", state_dir=state, snapshot_id="s2", ingest_run_id="b")
    summ = json.loads((out / "b" / "summary.json").read_text(encoding="utf-8"))
    assert summ["unchanged"] == 2
