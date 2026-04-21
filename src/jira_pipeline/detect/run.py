"""Orchestrate ingest, change detection, and state persistence."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jira_pipeline.change_detection.compare import compare_snapshots
from jira_pipeline.contracts.jira_ticket import JiraTicket
from jira_pipeline.contracts.processing_state import ProcessingState, RunRecord
from jira_pipeline.contracts.ticket_processing_state import TicketProcessingState
from jira_pipeline.ingest.batch import run_ingest
from jira_pipeline.state.store import (
    load_global_processing_state,
    load_ticket_states,
    save_global_processing_state,
    save_ticket_states,
)
from jira_pipeline.versioning import NORMALIZATION_VERSION

log = logging.getLogger(__name__)


@dataclass
class DetectRunResult:
    output_dir: Path
    state_dir: Path
    ingest_run_id: str
    snapshot_id: str
    changes_path: Path
    summary_path: Path


def _load_normalized_tickets(normalized_dir: Path) -> list[JiraTicket]:
    d = normalized_dir / "tickets"
    tickets: list[JiraTicket] = []
    for path in sorted(d.glob("*.json")):
        tickets.append(JiraTicket.model_validate(json.loads(path.read_text(encoding="utf-8"))))
    return tickets


def run_detect(
    *,
    input_path: Path,
    output_dir: Path,
    state_dir: Path,
    ingest_run_id: str | None = None,
    snapshot_id: str | None = None,
) -> DetectRunResult:
    """
    Ingest export into ``output_dir/normalized``, compare to ``state_dir/tickets``, write
    ``changes.json`` + ``summary.json`` under ``output_dir``, merge ticket state on disk.
    """
    out = output_dir.resolve()
    st_root = state_dir.resolve()
    normalized_root = out / "normalized"

    ingest = run_ingest(
        input_path=input_path,
        output_dir=normalized_root,
        ingest_run_id=ingest_run_id,
        snapshot_id=snapshot_id,
    )
    rid = ingest.ingest_run_id
    sid = ingest.manifest.snapshot_id

    prior_by_key = load_ticket_states(st_root)
    global_state = load_global_processing_state(st_root) or ProcessingState(schema_version="1.0.0")
    snapshot_from = global_state.last_successful_snapshot_id

    tickets = _load_normalized_tickets(normalized_root)
    changes, updated_states, summary = compare_snapshots(
        prior_by_key=prior_by_key,
        current_tickets=tickets,
        snapshot_id_from=snapshot_from,
        snapshot_id_to=sid,
        ingest_run_id=rid,
        normalization_version=NORMALIZATION_VERSION,
    )

    changes_path = out / "changes.json"
    summary_path = out / "summary.json"
    changes_path.write_text(
        json.dumps([c.model_dump(mode="json") for c in changes], indent=2) + "\n",
        encoding="utf-8",
    )
    summary_path.write_text(
        json.dumps(summary.to_json_dict(), indent=2) + "\n",
        encoding="utf-8",
    )

    meta: dict[str, Any] = {
        "ingest_run_id": rid,
        "snapshot_id": sid,
        "snapshot_id_from": snapshot_from,
        "normalization_version": NORMALIZATION_VERSION,
        "change_count": len(changes),
        "ticket_state_files_written": len(updated_states),
    }
    (out / "detect_meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    merged: dict[str, TicketProcessingState] = dict(prior_by_key)
    merged.update(updated_states)
    save_ticket_states(st_root, merged)

    started = datetime.now(timezone.utc)
    global_state.normalization_version = NORMALIZATION_VERSION
    global_state.last_successful_snapshot_id = sid
    global_state.last_ingest_run_id = rid
    global_state.updated_at = started
    global_state.run_history.append(
        RunRecord(
            schema_version="1.0.0",
            run_id=rid,
            started_at=started,
            finished_at=datetime.now(timezone.utc),
            command="detect run",
            status="success" if not ingest.errors else "partial",
            snapshot_id=sid,
            message=None,
            artifact_paths=[
                str(changes_path),
                str(summary_path),
                str(normalized_root / "manifest.json"),
            ],
        )
    )
    save_global_processing_state(st_root, global_state)

    log.info(
        "detect.done snapshot=%s changes=%s states=%s",
        sid,
        len(changes),
        len(merged),
    )

    return DetectRunResult(
        output_dir=out,
        state_dir=st_root,
        ingest_run_id=rid,
        snapshot_id=sid,
        changes_path=changes_path,
        summary_path=summary_path,
    )
