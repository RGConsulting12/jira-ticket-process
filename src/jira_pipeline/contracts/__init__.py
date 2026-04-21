"""Versioned domain contracts (Jira pipeline only)."""

from jira_pipeline.contracts.change_record import ChangeRecord
from jira_pipeline.contracts.classification_config import ClassificationConfig
from jira_pipeline.contracts.enums import (
    AssociationSource,
    ChangeType,
    DownstreamAction,
    MappingMethod,
    MappingSubjectType,
    ProvenanceActor,
)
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

__all__ = [
    "AssociationSource",
    "CandidateTicket",
    "CandidateValueStreamScore",
    "ClassificationConfig",
    "ChangeRecord",
    "ChangeType",
    "DownstreamAction",
    "EvidenceFreshness",
    "EvidenceFreshnessSummary",
    "EvidenceLineage",
    "EvidencePacket",
    "EvidenceRequirementSummary",
    "ExplicitAssociationRules",
    "IssueLinkRef",
    "JiraRelationships",
    "JiraTicket",
    "JiraTicketMetadata",
    "MappingDecision",
    "MappingMethod",
    "MappingSubjectType",
    "ProvenanceActor",
    "ProvenanceEntry",
    "ProcessingState",
    "Requirement",
    "RequirementClassification",
    "RequirementSourceRef",
    "RequirementTicketCandidate",
    "RetrievalConfig",
    "RunRecord",
    "SnapshotManifest",
    "SnapshotManifestStats",
    "TicketIndexEntry",
    "TicketProcessingState",
    "TicketValueStreamAssociation",
    "ValueStream",
    "ValueStreamProfile",
]
