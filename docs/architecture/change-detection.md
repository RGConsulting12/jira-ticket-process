# Change detection (Phase 3)

## Purpose

Compare a **new normalized snapshot** to **persisted per-ticket state** so weekly runs can:

- classify each ticket’s delta,
- emit auditable `ChangeRecord`s,
- plan **deterministic downstream actions** (recorded only until later phases execute them),
- update **freshness** without reprocessing unchanged tickets.

No LLM, agents, or external plan/delegation runtimes participate.

## What is compared?

For each ticket in the current export we compare three **fingerprints** (SHA-256 hex of canonical JSON) to the last persisted hashes:

| Slice | Payload (normalized in `ingest/normalize.py`) | Examples of included concepts |
|-------|-----------------------------------------------|-------------------------------|
| **Semantic** | `summary`, `description_text`, `acceptance_criteria_text`, `comments_digest` | Meaningful text for retrieval; acceptance criteria from common custom fields; recent comments when `fields.comment` exists in the export |
| **Metadata** | `issue_type`, `status`, `project_key` plus full `JiraTicketMetadata` (labels, components, priority, assignee, dates, remaining `custom_fields`) | Filtering, reporting, SLA-style logic later |
| **Relationships** | Full `JiraRelationships` (parent, subtasks, issue links, epic key, `value_stream_association_ids` placeholder) | Association / graph logic later |

Fingerprints on `JiraTicket` (`semantic_content_fingerprint`, `metadata_fingerprint`, `relationship_fingerprint`) **must match** these payloads; `TicketProcessingState` stores the same three hashes as `semantic_hash`, `metadata_hash`, `relationship_hash`.

## Hash algorithm

- JSON serialization: sorted keys, compact separators, UTF-8 (`hashing.canonical_json_dumps`).
- Digest: SHA-256 → lowercase hex.

**Stability:** Identical normalized payloads yield identical hashes across runs. `normalized_at` and `ingest_run_id` are **not** part of fingerprint payloads.

## Classification rules (explicit)

Let `prior` be `TicketProcessingState` for the ticket key, or missing.

1. **normalization_version_mismatch** — `prior` exists, ticket not “new”, and `prior.normalization_version != jira_pipeline.versioning.NORMALIZATION_VERSION`.  
   - **Primary type:** `normalization_version_mismatch` (not a multi-axis diff).  
   - **Rationale:** Hash semantics may have changed; force full replay.

2. **new** — No `prior`, or `prior.freshness_status == "absent_from_export"` (ticket reappears in export).

3. **removed** — `prior` existed with `freshness_status == "active"` but ticket key absent from current export.  
   - State is rewritten with `freshness_status = "absent_from_export"`; hashes are retained for audit.

4. Otherwise compute `semantic_changed`, `metadata_changed`, `relationship_changed` as boolean inequality vs `prior` hashes.

5. **unchanged** — All three booleans false.

6. Exactly one of semantic/metadata/relationship true → **semantic_changed** / **metadata_changed** / **relationship_changed**.

7. Two or three true → **multi_changed**.

`ChangeRecord.primary_change_type` is this rolled-up category; `change_types` lists contributing flags (and `normalization_version_mismatch` alone when applicable).

## Downstream actions (planned only)

| Primary type | Typical `planned_downstream_actions` |
|--------------|--------------------------------------|
| `new` | `full_processing` |
| `normalization_version_mismatch` | `full_processing` |
| `semantic_changed` | `re_embed_reindex` |
| `metadata_changed` | `update_report_filters` |
| `relationship_changed` | `rerun_associations` |
| `multi_changed` | Union of actions implied by each true axis (deduped, stable order) |
| `unchanged` | `last_seen_only` |
| `removed` | `record_removal` |

`recommended_actions` duplicates the same strings for human-readable logs.

**Deferred:** Executing embeddings, index updates, or association jobs — Phase 4+.

## Persistence layout

**State root** (`--state-dir`):

- `tickets/<KEY>.json` — `TicketProcessingState` per ticket (active or absent).
- `global_processing_state.json` — `ProcessingState` (cursor, `last_successful_snapshot_id`, `normalization_version`, `run_history`).

**Detect run output** (`--output-dir`):

- `normalized/` — Phase 2 artifacts (`manifest.json`, `tickets/*.json`, …).
- `changes.json` — array of `ChangeRecord`.
- `summary.json` — counts by category.
- `detect_meta.json` — run ids and paths.

## Code map

| Module | Role |
|--------|------|
| `change_detection/compare.py` | Classification + `ChangeRecord` build |
| `change_detection/actions.py` | Deterministic action routing |
| `state/store.py` | JSON load/save |
| `detect/run.py` | Ingest + compare + persist |

## Intentional limitations

- **Comments** only affect hashes when the export includes `fields.comment` (many exports omit it).
- **Acceptance criteria** detection uses heuristic custom field ids / names; tenants may need configuration later.
- **Removed** tickets are not deleted from state; they are marked absent for traceability.
