"""Validate committed JSON fixtures against Pydantic models."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from jira_pipeline.contracts import (
    ChangeRecord,
    ClassificationConfig,
    EvidencePacket,
    JiraTicket,
    MappingDecision,
    ProcessingState,
    Requirement,
    RequirementClassification,
    SnapshotManifest,
    TicketProcessingState,
    TicketValueStreamAssociation,
    ValueStream,
    ValueStreamProfile,
)

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "contracts"


@pytest.mark.parametrize(
    "filename,model",
    [
        ("jira_ticket.json", JiraTicket),
        ("requirement.json", Requirement),
        ("value_stream.json", ValueStream),
        ("snapshot_manifest.json", SnapshotManifest),
        ("change_record.json", ChangeRecord),
        ("processing_state.json", ProcessingState),
        ("mapping_decision.json", MappingDecision),
        ("evidence_packet.json", EvidencePacket),
        ("ticket_processing_state.json", TicketProcessingState),
        ("value_stream_profile.json", ValueStreamProfile),
        ("classification_config.json", ClassificationConfig),
        ("requirement_classification.json", RequirementClassification),
        ("ticket_value_stream_association.json", TicketValueStreamAssociation),
    ],
)
def test_fixture_roundtrip(filename: str, model: type) -> None:
    path = FIXTURES / filename
    data = json.loads(path.read_text(encoding="utf-8"))
    obj = model.model_validate(data)
    dumped = obj.model_dump(mode="json")
    obj2 = model.model_validate(dumped)
    assert obj2 == obj


def test_mapping_decision_confidence_bounds() -> None:
    path = FIXTURES / "mapping_decision.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["confidence"] = 1.5
    with pytest.raises(Exception):
        MappingDecision.model_validate(data)
