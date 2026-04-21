# Ingestion and normalization (Phase 2)

## Scope

- **Input:** Jira **JSON** export files (not XML in this phase).
- **Output:** Versioned artifacts under a run directory suitable for repeatable batch execution.

## Supported JSON shapes

The loader accepts:

1. A **JSON array** of issue objects  
2. An object with an **`issues`** array (common Jira search export style)  
3. An object with a **`values`** array (some paginated API dumps)

Each issue is expected to follow Jira REST shape: top-level `key`, `id`, and **`fields`** object.

## Normalization rules

- **Semantic content:** `summary` + `description_text` + `acceptance_criteria_text` (heuristic custom fields) + `comments_digest` (when `fields.comment` exists)  
  - Descriptions may be a **string** or **Atlassian Document Format (ADF)**; ADF is converted with a minimal text walk (`ingest/adf.py`).
- **Metadata:** Standard `fields` keys are mapped into `JiraTicketMetadata`. Any other `fields` key is copied into `metadata.custom_fields` as JSON-safe simplified values (see `normalize.py`). Fingerprinting for change detection **also** folds in `issue_type`, `status`, and `project_key` (see [change-detection.md](change-detection.md)).
- **Relationships:** Parent, subtasks, and issue links are normalized into `JiraRelationships`. **Epic key** is inferred when:
  - Parent issue type name contains `"epic"`, or
  - An issue link type name contains `"epic"` and the **outward** target is the epic, or
  - `customfield_10014` is a string issue key (common pattern; adjust per tenant if needed).

## Fingerprints

For each ticket, three **SHA-256** hashes (hex) are computed over **sorted-key JSON** (`hashing.canonical_json_dumps`):

1. `semantic_content_fingerprint` — `summary`, `description_text`, `acceptance_criteria_text`, `comments_digest`
2. `metadata_fingerprint` — `issue_type`, `status`, `project_key` merged with `JiraTicketMetadata.model_dump(mode="json")`
3. `relationship_fingerprint` — full `JiraRelationships.model_dump(mode="json")` (includes `value_stream_association_ids`)

These slices support Phase 3 change detection without diffing raw `raw_source`.

## Raw lineage

`JiraTicket.raw_source` retains the **full** issue object from the export for auditability.

## Batch outputs

`run_ingest(...)` writes:

| File | Content |
|------|---------|
| `manifest.json` | `SnapshotManifest` (index + stats) |
| `tickets/<KEY>.json` | One `JiraTicket` per successful normalization |
| `ingest_meta.json` | Run id, paths, counts |
| `ingest_errors.json` | Present only if per-issue failures occurred |

## CLI

```bash
jira-pipeline ingest run --input fixtures/jira/sample_export.json --output-dir artifacts/my-run
```

## Logging

Uses the standard `logging` package. With `--verbose`, DEBUG is enabled. The Rich handler surfaces human-readable lines; downstream phases may add JSONL file logging in the same spirit as pattern libraries (not wired to agent-skills runtime).

## Repeatability

- Pass explicit `--run-id` / `--snapshot-id` for deterministic identifiers in CI or replays.
- Same input file + same normalizer version should yield the same fingerprints (timestamps in `normalized_at` and new `ingest_run_id` will differ unless fixed in future enhancements).

## Agent-skills reuse

**None** as a code dependency. This phase follows the same **explicit contracts + batch CLI** approach as the architectural decision in [ADR 0002](../decisions/0002-domain-boundary.md). Optional future reuse: JSON Schema discipline or JSONL logging *patterns* only, documented if adopted.
