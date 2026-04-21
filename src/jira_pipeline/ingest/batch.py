"""Batch ingest: load export, normalize, write artifacts."""

from __future__ import annotations

import json
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jira_pipeline.contracts.jira_ticket import JiraTicket
from jira_pipeline.contracts.snapshot_manifest import (
    SnapshotManifest,
    SnapshotManifestStats,
    TicketIndexEntry,
)
from jira_pipeline.ingest.loader import IngestFormatError, load_issues_from_export
from jira_pipeline.ingest.normalize import normalize_issue

log = logging.getLogger(__name__)


@dataclass
class IngestBatchResult:
    ingest_run_id: str
    snapshot_id: str
    output_dir: Path
    tickets: list[JiraTicket] = field(default_factory=list)
    errors: list[dict[str, Any]] = field(default_factory=list)
    skipped: int = 0

    @property
    def manifest(self) -> SnapshotManifest:
        stats = SnapshotManifestStats(
            schema_version="1.0.0",
            issue_count=len(self.tickets),
            skipped_issues=self.skipped,
            errors=len(self.errors),
        )
        entries = [
            TicketIndexEntry(
                schema_version="1.0.0",
                ticket_key=t.ticket_key,
                jira_id=t.jira_id,
                semantic_content_fingerprint=t.semantic_content_fingerprint,
                metadata_fingerprint=t.metadata_fingerprint,
                relationship_fingerprint=t.relationship_fingerprint,
            )
            for t in self.tickets
        ]
        return SnapshotManifest(
            schema_version="1.0.0",
            snapshot_id=self.snapshot_id,
            captured_at=datetime.now(timezone.utc),
            ingest_run_id=self.ingest_run_id,
            source_files=[],
            tickets=entries,
            stats=stats,
            extras={},
        )


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, indent=2, default=_json_default, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _json_default(o: Any) -> Any:
    if isinstance(o, datetime):
        return o.isoformat()
    raise TypeError(f"Object of type {type(o)!r} is not JSON serializable")


def run_ingest(
    *,
    input_path: Path,
    output_dir: Path,
    ingest_run_id: str | None = None,
    snapshot_id: str | None = None,
) -> IngestBatchResult:
    """Load one export file, normalize tickets, write ``manifest.json`` and ``tickets/*.json``."""
    rid = ingest_run_id or uuid.uuid4().hex[:12]
    sid = snapshot_id or f"snap-{rid}"
    out = output_dir.resolve()
    tickets_dir = out / "tickets"
    tickets_dir.mkdir(parents=True, exist_ok=True)

    log.info("ingest.start run_id=%s input=%s output=%s", rid, input_path, out)

    try:
        raw_issues = load_issues_from_export(input_path)
    except IngestFormatError:
        log.exception("ingest.format_error path=%s", input_path)
        raise

    result = IngestBatchResult(
        ingest_run_id=rid,
        snapshot_id=sid,
        output_dir=out,
        skipped=0,
    )

    for idx, issue in enumerate(raw_issues):
        try:
            ticket = normalize_issue(issue, ingest_run_id=rid)
        except Exception as e:  # noqa: BLE001 — collect per-issue errors for batch
            log.warning("ingest.normalize_failed index=%s error=%s", idx, e)
            result.errors.append({"index": idx, "error": str(e), "key": issue.get("key")})
            continue
        result.tickets.append(ticket)
        tpath = tickets_dir / f"{ticket.ticket_key.replace('/', '_')}.json"
        _write_json(tpath, ticket.model_dump(mode="json"))

    manifest = result.manifest
    manifest.source_files = [str(input_path.resolve())]
    _write_json(out / "manifest.json", manifest.model_dump(mode="json"))

    meta = {
        "ingest_run_id": rid,
        "snapshot_id": sid,
        "input_file": str(input_path.resolve()),
        "ticket_count": len(result.tickets),
        "error_count": len(result.errors),
    }
    _write_json(out / "ingest_meta.json", meta)
    if result.errors:
        _write_json(out / "ingest_errors.json", result.errors)

    log.info(
        "ingest.done run_id=%s tickets=%s errors=%s",
        rid,
        len(result.tickets),
        len(result.errors),
    )
    return result
