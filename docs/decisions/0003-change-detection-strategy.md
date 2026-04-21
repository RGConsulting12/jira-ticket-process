# ADR 0003 — Change detection and incremental state

**Status:** Accepted  
**Date:** 2026-04-21

## Context

Weekly Jira exports must be processed efficiently. Re-embedding and re-associating every ticket on every run is wasteful. We need explicit **semantic / metadata / relationship** slices, **stable hashes**, **per-ticket persisted state**, and **deterministic change classification** without introducing agentic orchestration.

## Decision

1. **Three fingerprint slices** aligned with `JiraTicket` construction:
   - Semantic text includes summary, description, acceptance criteria (heuristic extraction), and optional comment digest.
   - Metadata includes issue type, status, project key, and the `JiraTicketMetadata` blob (labels, assignee, dates, remaining custom fields).
   - Relationships use the full `JiraRelationships` model including a placeholder `value_stream_association_ids` list for future phases.

2. **Per-ticket state** (`TicketProcessingState`) is the system of record for incremental compares, stored as JSON under `state-dir/tickets/`.

3. **Global cursor** (`ProcessingState` in `global_processing_state.json`) tracks `last_successful_snapshot_id`, `normalization_version`, and run history.

4. **Classification** produces a single **primary** `ChangeType` plus boolean axes; **`multi_changed`** means more than one axis differs.

5. **Normalization version mismatch** is a first-class outcome when stored `normalization_version` lags `NORMALIZATION_VERSION`, forcing **`full_processing`** regardless of hash equality.

6. **Removed tickets** are supported: issues missing from the export generate `removed` records and `freshness_status: absent_from_export` without deleting historical state files.

7. **Downstream actions** are **enumerated plans** only (`DownstreamAction`); execution is deferred.

## Alternatives considered

- **Single hash for whole ticket:** Rejected — cannot route partial recomputation.
- **Diff raw `raw_source`:** Rejected — noisy, vendor-specific, unstable ordering.
- **External plan/delegation runtime (agent-skills):** Rejected for core path per [ADR 0002](0002-domain-boundary.md).

## Consequences

- Bumping `NORMALIZATION_VERSION` intentionally churns tickets until state is rewritten.
- Acceptance criteria and comment coverage depend on export shape; tenants may need follow-up configuration.

## Review

Revisit when Phase 4 (classification) or Phase 6 (incremental execution) connects real workers to `planned_downstream_actions`.
