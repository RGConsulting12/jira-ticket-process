"""Phase 6 requirement → ticket retrieval and evidence packets."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from jira_pipeline.associate.versioning import ASSOCIATION_VERSION
from jira_pipeline.classify.taxonomy import load_taxonomy
from jira_pipeline.classify.versioning import CLASSIFICATION_VERSION
from jira_pipeline.contracts.classification_config import ClassificationConfig
from jira_pipeline.contracts.enums import AssociationSource
from jira_pipeline.contracts.evidence_packet import (
    EvidenceFreshness,
    EvidenceFreshnessSummary,
    EvidenceLineage,
    EvidencePacket,
)
from jira_pipeline.contracts.jira_ticket import JiraTicket
from jira_pipeline.contracts.processing_state import ProcessingState
from jira_pipeline.contracts.requirement import Requirement
from jira_pipeline.contracts.requirement_classification import (
    CandidateValueStreamScore,
    RequirementClassification,
)
from jira_pipeline.contracts.requirement_ticket_candidate import RequirementTicketCandidate
from jira_pipeline.contracts.retrieval_config import RetrievalConfig
from jira_pipeline.contracts.ticket_association import TicketValueStreamAssociation
from jira_pipeline.contracts.ticket_processing_state import TicketProcessingState
from jira_pipeline.retrieve.artifacts import write_evidence_artifacts
from jira_pipeline.retrieve.service import build_evidence_packets, scope_streams, ticket_matches_stream

ROOT = Path(__file__).resolve().parent.parent
TAX = ROOT / "config" / "value_streams" / "taxonomy.yaml"
JIRA_TICKET_FIXTURE = ROOT / "fixtures" / "contracts" / "jira_ticket.json"


def _ticket(key: str, **kwargs: object) -> JiraTicket:
    data = json.loads(JIRA_TICKET_FIXTURE.read_text(encoding="utf-8"))
    data["ticket_key"] = key
    data.update(kwargs)
    return JiraTicket.model_validate(data)


def _clf(**kwargs: object) -> RequirementClassification:
    base = {
        "schema_version": "1.0.0",
        "classification_id": "cls-test",
        "requirement_id": "req-clear-platform",
        "primary_value_stream": "vs-platform",
        "secondary_value_streams": ["vs-data"],
        "candidate_value_streams": [
            {
                "schema_version": "1.0.0",
                "value_stream_id": "vs-platform",
                "score": 1.0,
                "rule_score": 1.0,
                "semantic_score": None,
                "rank": 1,
            },
            {
                "schema_version": "1.0.0",
                "value_stream_id": "vs-data",
                "score": 0.5,
                "rule_score": 0.5,
                "semantic_score": None,
                "rank": 2,
            },
        ],
        "confidence": 1.0,
        "needs_review": False,
        "rationale": "test",
        "matched_features": {},
        "classification_version": CLASSIFICATION_VERSION,
    }
    base.update(kwargs)
    return RequirementClassification.model_validate(base)


def _assoc(
    ticket_id: str,
    *,
    primary: str | None,
    inferred: list[str],
    cand_scores: list[tuple[str, float]],
) -> TicketValueStreamAssociation:
    cands = [
        CandidateValueStreamScore(
            schema_version="1.0.0",
            value_stream_id=vid,
            score=sc,
            rule_score=sc,
            semantic_score=None,
            rank=i + 1,
        )
        for i, (vid, sc) in enumerate(cand_scores)
    ]
    return TicketValueStreamAssociation(
        schema_version="1.0.0",
        association_id=f"assoc-{ticket_id}",
        ticket_id=ticket_id,
        explicit_value_streams=[],
        inferred_value_streams=inferred,
        primary_value_stream=primary,
        candidate_value_streams=cands,
        confidence=0.9,
        needs_review=False,
        rationale="test",
        association_source=AssociationSource.INFERRED_ONLY,
        association_version=ASSOCIATION_VERSION,
    )


def test_ticket_matches_stream() -> None:
    a = _assoc("X-1", primary="vs-platform", inferred=["vs-data"], cand_scores=[("vs-platform", 1.0)])
    assert ticket_matches_stream(a, "vs-platform")
    assert ticket_matches_stream(a, "vs-data")
    assert not ticket_matches_stream(a, "vs-experience")


def test_scope_streams_primary_only_when_no_secondaries() -> None:
    clf = _clf()
    rcfg = RetrievalConfig(include_secondary_streams=False)
    assert scope_streams(clf, rcfg) == ["vs-platform"]


def test_scope_streams_includes_secondaries() -> None:
    clf = _clf()
    rcfg = RetrievalConfig(include_secondary_streams=True, max_secondary_streams_for_scope=5)
    assert scope_streams(clf, rcfg) == ["vs-platform", "vs-data"]


def test_single_stream_retrieval_finds_platform_ticket() -> None:
    profiles = load_taxonomy(TAX)
    req = Requirement(
        schema_version="1.0.0",
        requirement_id="req-clear-platform",
        title="CI pipeline",
        text="kubernetes deployment pipeline hardening",
        keywords=["pipeline"],
    )
    clf = _clf(
        secondary_value_streams=[],
        candidate_value_streams=[
            CandidateValueStreamScore(
                schema_version="1.0.0",
                value_stream_id="vs-platform",
                score=1.0,
                rule_score=1.0,
                semantic_score=None,
                rank=1,
            )
        ],
    )
    plat = _ticket("PLAT-1", summary="kubernetes ci pipeline", description_text="platform reliability")
    assoc_by = {
        "PLAT-1": _assoc(
            "PLAT-1",
            primary="vs-platform",
            inferred=["vs-platform"],
            cand_scores=[("vs-platform", 0.95), ("vs-data", 0.1)],
        )
    }
    packets = build_evidence_packets(
        [clf],
        {req.requirement_id: req},
        profiles,
        assoc_by,
        {plat.ticket_key: plat},
        {},
        None,
        ClassificationConfig(semantic_weight=0.0),
        RetrievalConfig(include_secondary_streams=False, top_k_candidates=10),
    )
    assert len(packets) == 1
    p = packets[0]
    assert p.candidate_count >= 1
    assert p.ranked_candidates[0].ticket_id == "PLAT-1"
    assert p.ranked_candidates[0].value_stream_id == "vs-platform"


def test_secondary_stream_includes_data_ticket_when_enabled() -> None:
    profiles = load_taxonomy(TAX)
    req = Requirement(
        schema_version="1.0.0",
        requirement_id="req-clear-platform",
        title="Mixed",
        text="platform and data lake observability",
        keywords=["platform", "data lake"],
    )
    clf = _clf()
    plat = _ticket("PLAT-1", summary="platform metrics", description_text="observability stack")
    data = _ticket("DATA-1", summary="data lake replication", description_text="etl validation nightly")
    assoc_by = {
        "PLAT-1": _assoc(
            "PLAT-1",
            primary="vs-platform",
            inferred=["vs-platform"],
            cand_scores=[("vs-platform", 1.0)],
        ),
        "DATA-1": _assoc(
            "DATA-1",
            primary="vs-data",
            inferred=["vs-data"],
            cand_scores=[("vs-data", 1.0)],
        ),
    }
    tickets = {plat.ticket_key: plat, data.ticket_key: data}
    on = build_evidence_packets(
        [clf],
        {req.requirement_id: req},
        profiles,
        assoc_by,
        tickets,
        {},
        None,
        ClassificationConfig(semantic_weight=0.0),
        RetrievalConfig(include_secondary_streams=True, top_k_candidates=10),
    )[0]
    off = build_evidence_packets(
        [clf],
        {req.requirement_id: req},
        profiles,
        assoc_by,
        tickets,
        {},
        None,
        ClassificationConfig(semantic_weight=0.0),
        RetrievalConfig(include_secondary_streams=False, top_k_candidates=10),
    )[0]
    ids_on = {c.ticket_id for c in on.ranked_candidates}
    ids_off = {c.ticket_id for c in off.ranked_candidates}
    assert "DATA-1" in ids_on
    assert "DATA-1" not in ids_off


def test_ranking_stability() -> None:
    profiles = load_taxonomy(TAX)
    req = Requirement(
        schema_version="1.0.0",
        requirement_id="req-clear-platform",
        title="CI pipeline",
        text="kubernetes deployment pipeline",
    )
    clf = _clf(secondary_value_streams=[])
    plat = _ticket("PLAT-1", summary="kubernetes ci pipeline", description_text="rollouts")
    assoc_by = {
        "PLAT-1": _assoc(
            "PLAT-1",
            primary="vs-platform",
            inferred=["vs-platform"],
            cand_scores=[("vs-platform", 0.9)],
        )
    }
    rcfg = RetrievalConfig(include_secondary_streams=False, top_k_candidates=5)
    args = (
        [clf],
        {req.requirement_id: req},
        profiles,
        assoc_by,
        {plat.ticket_key: plat},
        {},
        None,
        ClassificationConfig(semantic_weight=0.0),
        rcfg,
    )
    a = build_evidence_packets(*args)[0].ranked_candidates
    b = build_evidence_packets(*args)[0].ranked_candidates
    assert [x.model_dump(mode="json") for x in a] == [y.model_dump(mode="json") for y in b]


def test_freshness_absent_penalizes_score() -> None:
    profiles = load_taxonomy(TAX)
    req = Requirement(
        schema_version="1.0.0",
        requirement_id="req-clear-platform",
        title="CI pipeline",
        text="kubernetes deployment pipeline",
    )
    clf = _clf(secondary_value_streams=[])
    plat = _ticket("PLAT-1", summary="kubernetes ci pipeline", description_text="")
    assoc_by = {
        "PLAT-1": _assoc(
            "PLAT-1",
            primary="vs-platform",
            inferred=["vs-platform"],
            cand_scores=[("vs-platform", 0.9)],
        )
    }
    base_state = dict(
        schema_version="1.0.0",
        jira_id="1",
        last_seen_snapshot_id="snap-2026-W16",
        semantic_hash="a" * 64,
        metadata_hash="b" * 64,
        relationship_hash="c" * 64,
        normalization_version="3",
        last_ingest_run_id="run-x",
    )
    st_ok = TicketProcessingState(**base_state, ticket_key="PLAT-1", freshness_status="active")
    st_abs = TicketProcessingState(
        **base_state,
        ticket_key="PLAT-1",
        freshness_status="absent_from_export",
    )
    glo = ProcessingState(
        schema_version="1.0.0",
        last_successful_snapshot_id="snap-2026-W16",
        last_ingest_run_id="run-x",
    )
    rcfg = RetrievalConfig(include_secondary_streams=False, top_k_candidates=5)
    hi = build_evidence_packets(
        [clf],
        {req.requirement_id: req},
        profiles,
        assoc_by,
        {plat.ticket_key: plat},
        {"PLAT-1": st_ok},
        glo,
        ClassificationConfig(semantic_weight=0.0),
        rcfg,
    )[0].ranked_candidates[0].score
    lo = build_evidence_packets(
        [clf],
        {req.requirement_id: req},
        profiles,
        assoc_by,
        {plat.ticket_key: plat},
        {"PLAT-1": st_abs},
        glo,
        ClassificationConfig(semantic_weight=0.0),
        rcfg,
    )[0].ranked_candidates[0].score
    assert lo < hi


def test_stale_snapshot_annotation() -> None:
    profiles = load_taxonomy(TAX)
    req = Requirement(
        schema_version="1.0.0",
        requirement_id="req-clear-platform",
        title="CI pipeline",
        text="kubernetes deployment pipeline",
    )
    clf = _clf(secondary_value_streams=[])
    plat = _ticket("PLAT-1", summary="kubernetes ci pipeline", description_text="")
    assoc_by = {
        "PLAT-1": _assoc(
            "PLAT-1",
            primary="vs-platform",
            inferred=["vs-platform"],
            cand_scores=[("vs-platform", 0.9)],
        )
    }
    st = TicketProcessingState(
        schema_version="1.0.0",
        ticket_key="PLAT-1",
        jira_id="1",
        last_seen_snapshot_id="snap-old",
        semantic_hash="a" * 64,
        metadata_hash="b" * 64,
        relationship_hash="c" * 64,
        normalization_version="3",
        freshness_status="active",
    )
    glo = ProcessingState(
        schema_version="1.0.0",
        last_successful_snapshot_id="snap-new",
        last_ingest_run_id="run-x",
    )
    c = build_evidence_packets(
        [clf],
        {req.requirement_id: req},
        profiles,
        assoc_by,
        {plat.ticket_key: plat},
        {"PLAT-1": st},
        glo,
        ClassificationConfig(semantic_weight=0.0),
        RetrievalConfig(include_secondary_streams=False),
    )[0].ranked_candidates[0]
    assert "stale_snapshot" in c.rationale


def test_missing_ticket_json_still_emits_candidate() -> None:
    profiles = load_taxonomy(TAX)
    req = Requirement(
        schema_version="1.0.0",
        requirement_id="req-clear-platform",
        title="CI pipeline",
        text="kubernetes deployment pipeline",
    )
    clf = _clf(secondary_value_streams=[])
    assoc_by = {
        "GHOST-9": _assoc(
            "GHOST-9",
            primary="vs-platform",
            inferred=["vs-platform"],
            cand_scores=[("vs-platform", 0.85)],
        )
    }
    p = build_evidence_packets(
        [clf],
        {req.requirement_id: req},
        profiles,
        assoc_by,
        {},
        {},
        None,
        ClassificationConfig(semantic_weight=0.0),
        RetrievalConfig(include_secondary_streams=False),
    )[0]
    assert len(p.ranked_candidates) == 1
    assert p.ranked_candidates[0].freshness_status == "missing_ticket_json"
    assert p.freshness_summary.tickets_missing_json == 1


def test_evidence_packet_fixture_roundtrip() -> None:
    path = ROOT / "fixtures" / "contracts" / "evidence_packet.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    p = EvidencePacket.model_validate(data)
    p2 = EvidencePacket.model_validate(p.model_dump(mode="json"))
    assert p2 == p


def test_write_evidence_artifacts(tmp_path: Path) -> None:
    path = ROOT / "fixtures" / "contracts" / "evidence_packet.json"
    pkt = EvidencePacket.model_validate(json.loads(path.read_text(encoding="utf-8")))
    jp, mp = write_evidence_artifacts(tmp_path, [pkt])
    assert jp.is_file() and mp.is_file()
    loaded = json.loads(jp.read_text(encoding="utf-8"))
    assert loaded[0]["requirement_id"] == "req-001"


def test_evidence_packet_with_ranked_candidates_roundtrip() -> None:
    fixed = datetime(2026, 4, 21, 12, 0, tzinfo=timezone.utc)
    cand = RequirementTicketCandidate(
        requirement_id="r1",
        ticket_id="T-1",
        value_stream_id="vs-platform",
        rank=1,
        score=0.8,
        rationale="test",
        confidence=0.8,
    )
    pkt = EvidencePacket(
        packet_id="p1",
        requirement_id="r1",
        value_stream_scope=["vs-platform"],
        ranked_candidates=[cand],
        candidate_count=1,
        generated_at=fixed,
        freshness_summary=EvidenceFreshnessSummary(),
        freshness=EvidenceFreshness(snapshot_ids=[], generated_at=fixed, ingest_run_ids=[]),
        lineage=EvidenceLineage(),
    )
    pkt2 = EvidencePacket.model_validate(pkt.model_dump(mode="json"))
    assert pkt2.ranked_candidates[0].ticket_id == "T-1"
