"""JSON Schema export smoke test."""

from __future__ import annotations

from jira_pipeline.contracts.schema_registry import all_json_schemas


def test_all_schemas_have_properties() -> None:
    schemas = all_json_schemas()
    assert "jira_ticket" in schemas
    assert "properties" in schemas["jira_ticket"]
    assert "schema_version" in schemas["jira_ticket"]["properties"]
    assert "value_stream_profile" in schemas
    assert "requirement_classification" in schemas
    assert "explicit_association_rules" in schemas
    assert "ticket_value_stream_association" in schemas
    assert "requirement_ticket_candidate" in schemas
    assert "retrieval_config" in schemas
    assert "evidence_freshness_summary" in schemas
    assert "evidence_requirement_summary" in schemas
