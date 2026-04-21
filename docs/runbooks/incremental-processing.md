# Runbook: incremental processing (Phase 3)

## Prerequisites

- Python venv with `jira-pipeline` installed (`pip install -e ".[dev]"`).
- A **state directory** that will accumulate `tickets/*.json` and `global_processing_state.json`.

## First weekly run (cold start)

```bash
jira-pipeline detect run \
  --input /path/to/jira_week_01.json \
  --output-dir artifacts/detect/week_01 \
  --state-dir artifacts/pipeline_state
```

**Expect:**

- All tickets classified **`new`** (no prior state).
- `planned_downstream_actions` mostly **`full_processing`**.
- State dir populated; `global_processing_state.json` records `last_successful_snapshot_id`.

## Subsequent weekly run

```bash
jira-pipeline detect run \
  --input /path/to/jira_week_02.json \
  --output-dir artifacts/detect/week_02 \
  --state-dir artifacts/pipeline_state \
  --snapshot-id snap-2026-W17 \
  --run-id w17-ingest
```

**Expect:**

- Mix of **`unchanged`**, single-axis changes, **`multi_changed`**, **`new`**, **`removed`** (if issues dropped from export).
- `summary.json` gives counts; `changes.json` is the analyst/ops audit trail.

## Re-running the same export (idempotency check)

Running detect twice with **identical** normalized content and the same normalization version should yield **`unchanged`** for every ticket that was already active.

## Normalization version bump

When `jira_pipeline/versioning.py` → `NORMALIZATION_VERSION` increments after code changes:

- The next compare flags **`normalization_version_mismatch`** for tickets with older stored version.
- Planned action **`full_processing`** ensures downstream phases (when built) replay from new hashes.

**Operational note:** Coordinate version bumps with a maintenance window if many tickets will churn.

## Inspecting artifacts

| File | Use |
|------|-----|
| `output-dir/summary.json` | Quick health / churn dashboard |
| `output-dir/changes.json` | Ticket-level diff + planned work |
| `output-dir/normalized/tickets/*.json` | Canonical `JiraTicket` for the week |
| `state-dir/tickets/*.json` | Last fingerprints + freshness |
| `state-dir/global_processing_state.json` | Global cursor + run log |

## Failure handling

- **Per-issue ingest errors** still produce `ingest_errors.json` under `normalized/` (Phase 2 behavior). Detect continues with successfully normalized tickets.
- **Partial ingest:** `ProcessingState.run_history` entries use `status: partial` when ingest errors exist.

## Not covered here

- Executing `re_embed_reindex` / `rerun_associations` (future phases).
- LLM or agent adjudication.
