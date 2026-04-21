"""Compare normalized tickets to persisted per-ticket state."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any

from jira_pipeline.change_detection.actions import downstream_actions_for
from jira_pipeline.contracts.change_record import ChangeRecord
from jira_pipeline.contracts.enums import ChangeType, DownstreamAction
from jira_pipeline.contracts.jira_ticket import JiraTicket
from jira_pipeline.contracts.ticket_processing_state import TicketProcessingState


@dataclass
class CompareSummary:
    """Aggregate counts for a detect run."""

    snapshot_id_from: str | None
    snapshot_id_to: str
    total_current: int = 0
    new: int = 0
    removed: int = 0
    unchanged: int = 0
    semantic_changed: int = 0
    metadata_changed: int = 0
    relationship_changed: int = 0
    multi_changed: int = 0
    normalization_mismatch: int = 0
    extras: dict[str, Any] = field(default_factory=dict)

    def to_json_dict(self) -> dict[str, Any]:
        return {
            "snapshot_id_from": self.snapshot_id_from,
            "snapshot_id_to": self.snapshot_id_to,
            "total_current": self.total_current,
            "new": self.new,
            "removed": self.removed,
            "unchanged": self.unchanged,
            "semantic_changed": self.semantic_changed,
            "metadata_changed": self.metadata_changed,
            "relationship_changed": self.relationship_changed,
            "multi_changed": self.multi_changed,
            "normalization_mismatch": self.normalization_mismatch,
            "extras": self.extras,
        }


def _roll_primary(
    *,
    is_new: bool,
    sem: bool,
    meta: bool,
    rel: bool,
    norm_mismatch: bool,
) -> ChangeType:
    if norm_mismatch:
        return ChangeType.NORMALIZATION_VERSION_MISMATCH
    if is_new:
        return ChangeType.NEW
    if sem and meta and rel:
        return ChangeType.MULTI_CHANGED
    n = int(sem) + int(meta) + int(rel)
    if n == 0:
        return ChangeType.UNCHANGED
    if n > 1:
        return ChangeType.MULTI_CHANGED
    if sem:
        return ChangeType.SEMANTIC_CHANGED
    if meta:
        return ChangeType.METADATA_CHANGED
    return ChangeType.RELATIONSHIP_CHANGED


def compare_snapshots(
    *,
    prior_by_key: dict[str, TicketProcessingState],
    current_tickets: list[JiraTicket],
    snapshot_id_from: str | None,
    snapshot_id_to: str,
    ingest_run_id: str,
    normalization_version: str,
) -> tuple[list[ChangeRecord], dict[str, TicketProcessingState], CompareSummary]:
    """
    Classify each current ticket vs prior state; emit removed tickets not in current.

    Returns change records, updated per-ticket states (including absent markers), summary.
    """
    summary = CompareSummary(snapshot_id_from=snapshot_id_from, snapshot_id_to=snapshot_id_to)
    summary.total_current = len(current_tickets)

    current_by_key = {t.ticket_key: t for t in current_tickets}
    changes: list[ChangeRecord] = []
    updated_states: dict[str, TicketProcessingState] = {}

    def bump(primary: ChangeType) -> None:
        if primary == ChangeType.NEW:
            summary.new += 1
        elif primary == ChangeType.REMOVED:
            summary.removed += 1
        elif primary == ChangeType.UNCHANGED:
            summary.unchanged += 1
        elif primary == ChangeType.SEMANTIC_CHANGED:
            summary.semantic_changed += 1
        elif primary == ChangeType.METADATA_CHANGED:
            summary.metadata_changed += 1
        elif primary == ChangeType.RELATIONSHIP_CHANGED:
            summary.relationship_changed += 1
        elif primary == ChangeType.MULTI_CHANGED:
            summary.multi_changed += 1
        elif primary == ChangeType.NORMALIZATION_VERSION_MISMATCH:
            summary.normalization_mismatch += 1

    # Current tickets
    for key, ticket in sorted(current_by_key.items()):
        prior = prior_by_key.get(key)
        is_new = prior is None or prior.freshness_status == "absent_from_export"
        norm_mismatch = (
            prior is not None
            and not is_new
            and prior.normalization_version != normalization_version
        )

        sem = meta = rel = False
        semantic_before = metadata_before = relationship_before = None
        if prior is not None and not is_new and not norm_mismatch:
            semantic_before = prior.semantic_hash
            metadata_before = prior.metadata_hash
            relationship_before = prior.relationship_hash
            sem = prior.semantic_hash != ticket.semantic_content_fingerprint
            meta = prior.metadata_hash != ticket.metadata_fingerprint
            rel = prior.relationship_hash != ticket.relationship_fingerprint
        elif prior is not None and norm_mismatch:
            semantic_before = prior.semantic_hash
            metadata_before = prior.metadata_hash
            relationship_before = prior.relationship_hash

        semantic_after = ticket.semantic_content_fingerprint
        metadata_after = ticket.metadata_fingerprint
        relationship_after = ticket.relationship_fingerprint

        primary = _roll_primary(
            is_new=is_new,
            sem=sem,
            meta=meta,
            rel=rel,
            norm_mismatch=norm_mismatch,
        )
        bump(primary)

        detail_types: list[ChangeType] = []
        if primary == ChangeType.NEW:
            detail_types.append(ChangeType.NEW)
        elif primary == ChangeType.UNCHANGED:
            detail_types.append(ChangeType.UNCHANGED)
        elif primary == ChangeType.NORMALIZATION_VERSION_MISMATCH:
            detail_types.append(ChangeType.NORMALIZATION_VERSION_MISMATCH)
        else:
            if sem:
                detail_types.append(ChangeType.SEMANTIC_CHANGED)
            if meta:
                detail_types.append(ChangeType.METADATA_CHANGED)
            if rel:
                detail_types.append(ChangeType.RELATIONSHIP_CHANGED)
            if primary == ChangeType.MULTI_CHANGED and not detail_types:
                detail_types = [
                    ChangeType.SEMANTIC_CHANGED,
                    ChangeType.METADATA_CHANGED,
                    ChangeType.RELATIONSHIP_CHANGED,
                ]

        planned = downstream_actions_for(
            primary=primary,
            semantic_changed=sem if primary != ChangeType.NORMALIZATION_VERSION_MISMATCH else False,
            metadata_changed=meta if primary != ChangeType.NORMALIZATION_VERSION_MISMATCH else False,
            relationship_changed=rel if primary != ChangeType.NORMALIZATION_VERSION_MISMATCH else False,
        )

        summary_text = f"{primary.value}"
        if primary == ChangeType.MULTI_CHANGED:
            summary_text += f" (semantic={sem}, metadata={meta}, relationship={rel})"

        cr = ChangeRecord(
            schema_version="1.0.0",
            change_id=f"chg-{uuid.uuid4().hex[:12]}",
            snapshot_id_from=snapshot_id_from,
            snapshot_id_to=snapshot_id_to,
            ticket_key=key,
            primary_change_type=primary,
            change_types=detail_types or [primary],
            semantic_changed=sem,
            metadata_changed=meta,
            relationship_changed=rel,
            semantic_before=semantic_before,
            semantic_after=semantic_after,
            metadata_before=metadata_before,
            metadata_after=metadata_after,
            relationship_before=relationship_before,
            relationship_after=relationship_after,
            summary=summary_text,
            planned_downstream_actions=planned,
            recommended_actions=[p.value for p in planned],
        )
        changes.append(cr)

        updated_states[key] = TicketProcessingState(
            schema_version="1.0.0",
            ticket_key=key,
            jira_id=ticket.jira_id,
            last_seen_snapshot_id=snapshot_id_to,
            semantic_hash=ticket.semantic_content_fingerprint,
            metadata_hash=ticket.metadata_fingerprint,
            relationship_hash=ticket.relationship_fingerprint,
            normalization_version=normalization_version,
            freshness_status="active",
            last_ingest_run_id=ingest_run_id,
        )

    # Removed: in prior active but not in current
    prior_keys_active = {
        k
        for k, st in prior_by_key.items()
        if st.freshness_status == "active" and k not in current_by_key
    }
    for key in sorted(prior_keys_active):
        prior = prior_by_key[key]
        primary = ChangeType.REMOVED
        bump(primary)
        planned: list[DownstreamAction] = downstream_actions_for(
            primary=primary,
            semantic_changed=False,
            metadata_changed=False,
            relationship_changed=False,
        )
        cr = ChangeRecord(
            schema_version="1.0.0",
            change_id=f"chg-{uuid.uuid4().hex[:12]}",
            snapshot_id_from=snapshot_id_from,
            snapshot_id_to=snapshot_id_to,
            ticket_key=key,
            primary_change_type=primary,
            change_types=[ChangeType.REMOVED],
            semantic_changed=False,
            metadata_changed=False,
            relationship_changed=False,
            semantic_before=prior.semantic_hash,
            semantic_after=None,
            metadata_before=prior.metadata_hash,
            metadata_after=None,
            relationship_before=prior.relationship_hash,
            relationship_after=None,
            summary="Ticket absent from current export",
            planned_downstream_actions=planned,
            recommended_actions=[p.value for p in planned],
        )
        changes.append(cr)

        updated_states[key] = TicketProcessingState(
            schema_version="1.0.0",
            ticket_key=key,
            jira_id=prior.jira_id,
            last_seen_snapshot_id=snapshot_id_to,
            semantic_hash=prior.semantic_hash,
            metadata_hash=prior.metadata_hash,
            relationship_hash=prior.relationship_hash,
            normalization_version=normalization_version,
            freshness_status="absent_from_export",
            last_ingest_run_id=ingest_run_id,
        )

    return changes, updated_states, summary
