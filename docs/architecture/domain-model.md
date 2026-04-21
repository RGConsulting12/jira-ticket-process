# Domain model (Phases 1–3)

This document describes **Jira-pipeline domain** entities. They are intentionally **separate** from any plan/delegation schemas in external agent-skills runtimes.

## Schema versioning

- Each entity carries **`schema_version`** (semver string). Today all examples use **`1.0.0`**.
- Breaking JSON shape changes bump **`schema_version`** and are recorded in ADRs.
- JSON Schema artifacts for validation live under [`fixtures/schemas/`](../../fixtures/schemas/) (generated via `jira-pipeline export-schemas`).

## Entities

### JiraTicket

Normalized issue record after ingest. Carries:

- Identity: `ticket_key`, `jira_id`, `project_key`, `issue_type`, `status`
- **Semantic slice:** `summary`, `description_text`, `acceptance_criteria_text` (heuristic custom fields), `comments_digest` (when export includes comments)
- **Metadata slice:** `JiraTicketMetadata` — priority, labels, components, timestamps, and `custom_fields` for non-standard `fields` keys (fingerprint also folds in `issue_type`, `status`, `project_key` — see [change-detection.md](change-detection.md))
- **Relationship slice:** `JiraRelationships` — parent, subtasks, `issue_links`, inferred `epic_key`, optional `value_stream_association_ids` (placeholder for later phases)
- **Fingerprints:** SHA-256 (hex) over canonical JSON for semantic, metadata, and relationship payloads
- **Lineage:** `raw_source` stores the full issue object from the export; `ingest_run_id` and `normalized_at` tie the record to a batch

### Requirement

Structured requirement narrative: `text` (JSON alias `body`), optional `source_document`, `section` / `subsection`, `context_window`, `keywords`, plus `RequirementSourceRef` sources. `provisional_value_stream_ids` are non-authoritative hints. Phase 4 adds `RequirementClassification` artifacts separately from this entity.

### ValueStream

Structured profile used later for classification (keywords, anti-keywords, owners).

### SnapshotManifest

Batch snapshot index: `snapshot_id`, `captured_at`, `ingest_run_id`, `source_files`, and `tickets` as `TicketIndexEntry` rows (keys + three fingerprints). `stats` holds counts and error totals.

### ChangeRecord

Per-ticket delta for one detect run: `primary_change_type`, `change_types`, `semantic_changed` / `metadata_changed` / `relationship_changed`, before/after hashes, `planned_downstream_actions` (`DownstreamAction`), `detected_at`. See [change-detection.md](change-detection.md).

### TicketProcessingState

Persisted incremental cursor **per ticket**: last seen snapshot, three hashes, `normalization_version`, `freshness_status` (`active` | `absent_from_export`), `last_processed_at`.

### ProcessingState

Global cursor: `normalization_version`, last successful snapshot, run history, optional embedding model id, `pending_change_ids`.

### MappingDecision

Audit-friendly mapping for ticket or requirement → value streams: `method`, `confidence`, `rationale`, `provenance`.

### EvidencePacket

Analyst bundle linking a requirement to candidate tickets with freshness and lineage (retrieval implementation expands in Phase 7).

## Code layout

| Path | Role |
|------|------|
| `src/jira_pipeline/contracts/` | Pydantic models + `schema_registry.py` |
| `fixtures/contracts/*.json` | One valid example per top-level entity |
| `src/jira_pipeline/hashing.py` | Canonical JSON + SHA-256 for fingerprints |
| `src/jira_pipeline/versioning.py` | `NORMALIZATION_VERSION` (bump when fingerprint inputs change) |
| `src/jira_pipeline/state/` | JSON persistence for ticket + global state |
| `src/jira_pipeline/change_detection/` | Compare + action routing |

## Sample payloads

- Entity examples: [`fixtures/contracts/`](../../fixtures/contracts/)
- Jira export example: [`fixtures/jira/sample_export.json`](../../fixtures/jira/sample_export.json)
