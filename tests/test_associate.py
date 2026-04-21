"""Phase 5 ticket ↔ value stream association."""

from __future__ import annotations

import json
from pathlib import Path

from jira_pipeline.associate.artifacts import write_association_artifacts
from jira_pipeline.associate.service import associate_ticket
from jira_pipeline.classify.taxonomy import load_taxonomy
from jira_pipeline.contracts.classification_config import ClassificationConfig
from jira_pipeline.contracts.enums import AssociationSource
from jira_pipeline.contracts.explicit_association_rules import ExplicitAssociationRules
from jira_pipeline.contracts.jira_ticket import JiraTicket
from jira_pipeline.contracts.ticket_association import TicketValueStreamAssociation
from jira_pipeline.contracts.value_stream_profile import ValueStreamProfile

ROOT = Path(__file__).resolve().parent.parent
TAX = ROOT / "config" / "value_streams" / "taxonomy.yaml"
TICKET_FIXTURE = ROOT / "fixtures" / "contracts" / "jira_ticket.json"


def _base_ticket() -> JiraTicket:
    return JiraTicket.model_validate(json.loads(TICKET_FIXTURE.read_text(encoding="utf-8")))


def _tied_keyword_profiles() -> list[ValueStreamProfile]:
    """Two profiles that score identically on the same keyword (zero margin)."""
    return [
        ValueStreamProfile(
            schema_version="1.0.0",
            value_stream_id="vs-a",
            name="Stream A",
            keywords=["overlapkw"],
        ),
        ValueStreamProfile(
            schema_version="1.0.0",
            value_stream_id="vs-b",
            name="Stream B",
            keywords=["overlapkw"],
        ),
    ]


def test_explicit_metadata_primary_without_profiles() -> None:
    t = _base_ticket()
    meta = t.metadata.model_copy(update={"labels": ["stream-platform"]})
    t = t.model_copy(update={"metadata": meta})
    rules = ExplicitAssociationRules(
        schema_version="1.0.0",
        label_exact={"stream-platform": "vs-platform"},
    )
    out = associate_ticket(t, [], rules, ClassificationConfig())
    assert out.primary_value_stream == "vs-platform"
    assert out.explicit_value_streams == ["vs-platform"]
    assert out.association_source == AssociationSource.EXPLICIT_ONLY
    assert not out.needs_review


def test_inferred_when_no_explicit_rules() -> None:
    profiles = load_taxonomy(TAX)
    t = _base_ticket()
    t = t.model_copy(
        update={
            "summary": "Snowflake ETL into the data lake",
            "description_text": "Replicate operational data for analytics.",
        }
    )
    rules = ExplicitAssociationRules()
    out = associate_ticket(t, profiles, rules, ClassificationConfig(semantic_weight=0.0))
    assert out.association_source == AssociationSource.INFERRED_ONLY
    assert out.primary_value_stream == "vs-data"
    assert "vs-data" in out.inferred_value_streams
    assert not out.needs_review


def test_ambiguous_multi_explicit_withholds_primary() -> None:
    profiles = load_taxonomy(TAX)
    t = _base_ticket()
    meta = t.metadata.model_copy(update={"labels": ["stream-platform", "stream-data"]})
    t = t.model_copy(update={"metadata": meta})
    rules = ExplicitAssociationRules(
        label_exact={
            "stream-platform": "vs-platform",
            "stream-data": "vs-data",
        }
    )
    out = associate_ticket(t, profiles, rules, ClassificationConfig())
    assert out.association_source == AssociationSource.AMBIGUOUS
    assert out.primary_value_stream is None
    assert out.needs_review
    assert set(out.explicit_value_streams) == {"vs-platform", "vs-data"}


def test_low_confidence_inferred_need_review() -> None:
    """Tied top combined scores → zero margin → primary withheld (deterministic review)."""
    profiles = _tied_keyword_profiles()
    t = _base_ticket()
    t = t.model_copy(
        update={
            "summary": "overlapkw work item",
            "description_text": "",
        }
    )
    out = associate_ticket(
        t, profiles, ExplicitAssociationRules(), ClassificationConfig(semantic_weight=0.0)
    )
    assert out.association_source == AssociationSource.INFERRED_ONLY
    assert out.needs_review
    assert out.primary_value_stream is None


def test_explicit_conflicts_with_inference() -> None:
    profiles = load_taxonomy(TAX)
    t = _base_ticket()
    meta = t.metadata.model_copy(update={"labels": ["stream-platform"]})
    t = t.model_copy(
        update={
            "metadata": meta,
            "summary": "Snowflake ETL data lake pipeline",
            "description_text": "Analytics warehouse load.",
        }
    )
    rules = ExplicitAssociationRules(label_exact={"stream-platform": "vs-platform"})
    out = associate_ticket(t, profiles, rules, ClassificationConfig(semantic_weight=0.0))
    assert out.association_source == AssociationSource.CONFLICTED
    assert out.needs_review
    assert out.primary_value_stream == "vs-platform"
    assert out.confidence <= 0.55


def test_blended_when_explicit_matches_top_inference() -> None:
    profiles = load_taxonomy(TAX)
    t = _base_ticket()
    meta = t.metadata.model_copy(update={"labels": ["stream-platform"]})
    t = t.model_copy(
        update={
            "metadata": meta,
            "summary": "Kubernetes CI pipeline hardening",
            "description_text": "Platform reliability.",
        }
    )
    rules = ExplicitAssociationRules(label_exact={"stream-platform": "vs-platform"})
    out = associate_ticket(t, profiles, rules, ClassificationConfig(semantic_weight=0.0))
    assert out.association_source == AssociationSource.BLENDED
    assert out.primary_value_stream == "vs-platform"
    assert not out.needs_review


def test_association_fixture_roundtrip() -> None:
    path = ROOT / "fixtures" / "contracts" / "ticket_value_stream_association.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    obj = TicketValueStreamAssociation.model_validate(data)
    obj2 = TicketValueStreamAssociation.model_validate(obj.model_dump(mode="json"))
    assert obj2 == obj


def test_write_association_artifacts(tmp_path: Path) -> None:
    path = ROOT / "fixtures" / "contracts" / "ticket_value_stream_association.json"
    obj = TicketValueStreamAssociation.model_validate(
        json.loads(path.read_text(encoding="utf-8"))
    )
    jp, mp = write_association_artifacts(tmp_path, [obj])
    assert jp.is_file() and mp.is_file()
    loaded = json.loads(jp.read_text(encoding="utf-8"))
    assert len(loaded) == 1
    assert loaded[0]["ticket_id"] == "DEMO-101"
