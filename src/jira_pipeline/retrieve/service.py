"""Build evidence packets from classifications, associations, tickets, and state."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Iterable

from jira_pipeline.contracts.classification_config import ClassificationConfig
from jira_pipeline.contracts.evidence_packet import (
    EvidenceFreshness,
    EvidenceFreshnessSummary,
    EvidenceLineage,
    EvidencePacket,
    EvidenceRequirementSummary,
)
from jira_pipeline.contracts.jira_ticket import JiraTicket
from jira_pipeline.contracts.processing_state import ProcessingState
from jira_pipeline.contracts.requirement import Requirement
from jira_pipeline.contracts.requirement_classification import RequirementClassification
from jira_pipeline.contracts.requirement_ticket_candidate import RequirementTicketCandidate
from jira_pipeline.contracts.retrieval_config import RetrievalConfig
from jira_pipeline.contracts.ticket_association import TicketValueStreamAssociation
from jira_pipeline.contracts.ticket_processing_state import TicketProcessingState
from jira_pipeline.contracts.value_stream_profile import ValueStreamProfile
from jira_pipeline.retrieve.scoring import score_req_ticket_for_stream
from jira_pipeline.retrieve.versioning import EVIDENCE_PACKET_VERSION


def ticket_matches_stream(assoc: TicketValueStreamAssociation, stream_id: str) -> bool:
    if assoc.primary_value_stream == stream_id:
        return True
    if stream_id in assoc.explicit_value_streams:
        return True
    if stream_id in assoc.inferred_value_streams:
        return True
    return False


def scope_streams(clf: RequirementClassification, rcfg: RetrievalConfig) -> list[str]:
    streams: list[str] = []
    if clf.primary_value_stream:
        streams.append(clf.primary_value_stream)
    if rcfg.include_secondary_streams:
        for s in clf.secondary_value_streams[: rcfg.max_secondary_streams_for_scope]:
            if s not in streams:
                streams.append(s)
    if not streams:
        ordered = sorted(
            clf.candidate_value_streams,
            key=lambda c: (c.rank, c.value_stream_id),
        )
        for c in ordered:
            if c.score > 0:
                streams.append(c.value_stream_id)
                break
    return streams


def _freshness_parts(
    ticket: JiraTicket | None,
    tstate: TicketProcessingState | None,
    ref_snapshot: str | None,
    rcfg: RetrievalConfig,
) -> tuple[float, str, str | None, str]:
    notes: list[str] = []
    if ticket is None:
        notes.append("missing_ticket_json")
        return (
            rcfg.absent_ticket_score_factor,
            "missing_ticket_json",
            None,
            "; ".join(notes),
        )
    if tstate is None:
        notes.append("unknown_ticket_state")
        return rcfg.unknown_state_score_factor, "unknown", None, "; ".join(notes)

    mult = 1.0
    status = tstate.freshness_status
    last_seen = tstate.last_seen_snapshot_id
    if status == "absent_from_export":
        mult *= rcfg.absent_freshness_status_factor
        notes.append("freshness_status=absent_from_export")
    if ref_snapshot and last_seen and last_seen != ref_snapshot:
        mult *= rcfg.stale_snapshot_factor
        notes.append(f"stale_snapshot({last_seen}!={ref_snapshot})")

    fs = "absent_from_export" if status == "absent_from_export" else "active"
    return mult, fs, last_seen, "; ".join(notes) if notes else "state_ok"


def _preview(text: str, max_len: int = 400) -> str:
    t = text.strip().replace("\n", " ")
    if len(t) <= max_len:
        return t
    return t[: max_len - 3] + "..."


def build_evidence_packet(
    req: Requirement | None,
    clf: RequirementClassification,
    profiles_by_id: dict[str, ValueStreamProfile],
    assoc_by_ticket: dict[str, TicketValueStreamAssociation],
    tickets_by_key: dict[str, JiraTicket],
    ticket_states: dict[str, TicketProcessingState],
    global_state: ProcessingState | None,
    clf_cfg: ClassificationConfig,
    rcfg: RetrievalConfig,
    *,
    generated_at: datetime | None = None,
) -> EvidencePacket:
    gen_at = generated_at or datetime.now(timezone.utc)
    ref_snap = global_state.last_successful_snapshot_id if global_state else None

    streams = scope_streams(clf, rcfg)
    raw_rows: list[RequirementTicketCandidate] = []

    for stream_id in streams:
        profile = profiles_by_id.get(stream_id)
        if profile is None:
            continue
        for ticket_id, assoc in sorted(assoc_by_ticket.items()):
            if not ticket_matches_stream(assoc, stream_id):
                continue
            ticket = tickets_by_key.get(ticket_id)
            tstate = ticket_states.get(ticket_id)
            base, kw, tax, assoc_s, sem, matched, stub = score_req_ticket_for_stream(
                req or _minimal_req(clf.requirement_id),
                ticket,
                profile,
                assoc,
                stream_id,
                clf_cfg,
                rcfg,
            )
            fmult, fstat, last_seen, fnote = _freshness_parts(
                ticket, tstate, ref_snap, rcfg
            )
            final = min(1.0, max(0.0, base * fmult))
            rationale = f"{stub}; freshness: {fnote} (×{fmult:.3f})."

            raw_rows.append(
                RequirementTicketCandidate(
                    requirement_id=clf.requirement_id,
                    ticket_id=ticket_id,
                    value_stream_id=stream_id,
                    rank=1,
                    score=round(final, 6),
                    keyword_overlap=round(kw, 6),
                    taxonomy_alignment=round(tax, 6),
                    association_strength=round(assoc_s, 6),
                    semantic_similarity=round(sem, 6) if sem is not None else None,
                    base_score=round(base, 6),
                    freshness_multiplier=round(fmult, 6),
                    confidence=round(final, 6),
                    freshness_status=fstat,
                    last_seen_snapshot_id=last_seen,
                    rationale=rationale,
                    matched_features=matched,
                )
            )

    raw_rows.sort(key=lambda r: (-r.score, r.ticket_id, r.value_stream_id))
    ranked = []
    for i, row in enumerate(raw_rows[: rcfg.top_k_candidates], start=1):
        ranked.append(row.model_copy(update={"rank": i}))

    summary = _freshness_summary(ranked, ref_snap)
    req_summary = None
    if req is not None:
        req_summary = EvidenceRequirementSummary(
            requirement_id=req.requirement_id,
            title=req.title,
            text_preview=_preview(req.text),
        )
    else:
        req_summary = EvidenceRequirementSummary(
            requirement_id=clf.requirement_id,
            title="",
            text_preview="",
        )

    lineage_hashes: dict[str, str] = {}
    for c in ranked:
        t = tickets_by_key.get(c.ticket_id)
        if t:
            lineage_hashes[c.ticket_id] = t.semantic_content_fingerprint

    snap_ids = [ref_snap] if ref_snap else []
    ingest_ids = (
        [global_state.last_ingest_run_id]
        if global_state and global_state.last_ingest_run_id
        else []
    )

    return EvidencePacket(
        packet_id=f"evp-{uuid.uuid4().hex[:12]}",
        requirement_id=clf.requirement_id,
        value_stream_scope=streams,
        ranked_candidates=ranked,
        candidate_count=len(ranked),
        requirement_summary=req_summary,
        packet_version=EVIDENCE_PACKET_VERSION,
        generated_at=gen_at,
        freshness_summary=summary,
        freshness=EvidenceFreshness(
            snapshot_ids=[s for s in snap_ids if s],
            generated_at=gen_at,
            ingest_run_ids=[x for x in ingest_ids if x],
        ),
        lineage=EvidenceLineage(content_hashes=lineage_hashes),
    )


def _minimal_req(requirement_id: str) -> Requirement:
    return Requirement(
        schema_version="1.0.0",
        requirement_id=requirement_id,
        title="",
        text="",
    )


def _freshness_summary(
    ranked: list[RequirementTicketCandidate],
    ref_snap: str | None,
) -> EvidenceFreshnessSummary:
    s = EvidenceFreshnessSummary(reference_snapshot_id=ref_snap)
    for r in ranked:
        if r.freshness_status == "active":
            s.tickets_active += 1
        elif r.freshness_status == "absent_from_export":
            s.tickets_absent_state += 1
        elif r.freshness_status == "missing_ticket_json":
            s.tickets_missing_json += 1
        else:
            s.tickets_unknown_state += 1
        if (
            r.last_seen_snapshot_id
            and ref_snap
            and r.last_seen_snapshot_id != ref_snap
            and r.freshness_status != "missing_ticket_json"
        ):
            s.tickets_stale_snapshot += 1
    return s


def build_evidence_packets(
    classifications: Iterable[RequirementClassification],
    requirements_by_id: dict[str, Requirement],
    profiles: list[ValueStreamProfile],
    assoc_by_ticket: dict[str, TicketValueStreamAssociation],
    tickets_by_key: dict[str, JiraTicket],
    ticket_states: dict[str, TicketProcessingState],
    global_state: ProcessingState | None,
    clf_cfg: ClassificationConfig,
    rcfg: RetrievalConfig,
) -> list[EvidencePacket]:
    pid = {p.value_stream_id: p for p in profiles}
    return [
        build_evidence_packet(
            requirements_by_id.get(clf.requirement_id),
            clf,
            pid,
            assoc_by_ticket,
            tickets_by_key,
            ticket_states,
            global_state,
            clf_cfg,
            rcfg,
        )
        for clf in classifications
    ]
