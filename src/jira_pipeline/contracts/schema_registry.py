"""JSON Schema export for domain entities."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from jira_pipeline.contracts.base import export_json_schema
from jira_pipeline.contracts.change_record import ChangeRecord
from jira_pipeline.contracts.classification_config import ClassificationConfig
from jira_pipeline.contracts.explicit_association_rules import ExplicitAssociationRules
from jira_pipeline.contracts.evidence_packet import (
    CandidateTicket,
    EvidenceFreshness,
    EvidenceFreshnessSummary,
    EvidenceLineage,
    EvidencePacket,
    EvidenceRequirementSummary,
)
from jira_pipeline.contracts.jira_ticket import (
    IssueLinkRef,
    JiraRelationships,
    JiraTicket,
    JiraTicketMetadata,
)
from jira_pipeline.contracts.mapping_decision import MappingDecision, ProvenanceEntry
from jira_pipeline.contracts.processing_state import ProcessingState, RunRecord
from jira_pipeline.contracts.requirement import Requirement, RequirementSourceRef
from jira_pipeline.contracts.requirement_classification import (
    CandidateValueStreamScore,
    RequirementClassification,
)
from jira_pipeline.contracts.requirement_ticket_candidate import RequirementTicketCandidate
from jira_pipeline.contracts.retrieval_config import RetrievalConfig
from jira_pipeline.contracts.snapshot_manifest import (
    SnapshotManifest,
    SnapshotManifestStats,
    TicketIndexEntry,
)
from jira_pipeline.contracts.ticket_association import TicketValueStreamAssociation
from jira_pipeline.contracts.ticket_processing_state import TicketProcessingState
from jira_pipeline.contracts.value_stream import ValueStream
from jira_pipeline.contracts.value_stream_profile import ValueStreamProfile

_SCHEMA_MODELS: list[tuple[str, type[BaseModel]]] = [
    ("jira_ticket", JiraTicket),
    ("jira_ticket_metadata", JiraTicketMetadata),
    ("jira_relationships", JiraRelationships),
    ("issue_link_ref", IssueLinkRef),
    ("requirement", Requirement),
    ("requirement_source_ref", RequirementSourceRef),
    ("value_stream", ValueStream),
    ("value_stream_profile", ValueStreamProfile),
    ("classification_config", ClassificationConfig),
    ("explicit_association_rules", ExplicitAssociationRules),
    ("requirement_classification", RequirementClassification),
    ("ticket_value_stream_association", TicketValueStreamAssociation),
    ("candidate_value_stream_score", CandidateValueStreamScore),
    ("snapshot_manifest", SnapshotManifest),
    ("ticket_index_entry", TicketIndexEntry),
    ("snapshot_manifest_stats", SnapshotManifestStats),
    ("change_record", ChangeRecord),
    ("processing_state", ProcessingState),
    ("run_record", RunRecord),
    ("mapping_decision", MappingDecision),
    ("provenance_entry", ProvenanceEntry),
    ("evidence_packet", EvidencePacket),
    ("evidence_freshness", EvidenceFreshness),
    ("evidence_freshness_summary", EvidenceFreshnessSummary),
    ("evidence_requirement_summary", EvidenceRequirementSummary),
    ("evidence_lineage", EvidenceLineage),
    ("candidate_ticket", CandidateTicket),
    ("requirement_ticket_candidate", RequirementTicketCandidate),
    ("retrieval_config", RetrievalConfig),
    ("ticket_processing_state", TicketProcessingState),
]


def all_json_schemas() -> dict[str, dict[str, Any]]:
    return {name: export_json_schema(model, title=name) for name, model in _SCHEMA_MODELS}


def write_json_schemas(output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, schema in all_json_schemas().items():
        path = output_dir / f"{name}.schema.json"
        path.write_text(json.dumps(schema, indent=2, sort_keys=True) + "\n", encoding="utf-8")
