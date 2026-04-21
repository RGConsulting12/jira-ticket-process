# Runbook: requirement → ticket evidence packets

## Purpose

Generate ranked Jira ticket candidates for each classified requirement, with deterministic scoring and freshness annotations, for human review before any mapping decision or automation.

## Inputs

| Input | Source |
| --- | --- |
| Classifications | `classifications.json` from `jira-pipeline classify run` |
| Associations | `ticket_associations.json` from `jira-pipeline associate run` |
| Tickets | Directory of `JiraTicket` `*.json` (e.g. `normalized/tickets/`) |
| Requirements | Same JSON as classify (`--requirements`) for titles/text in packets and scoring |
| Taxonomy | Same `taxonomy.yaml` as classify/associate (profile text for alignment scoring) |
| State (optional) | `--state-dir` pointing at detect state (`global_processing_state.json` + `tickets/*.json`) |

## Command

```bash
jira-pipeline retrieve run \
  --classifications artifacts/classify/run1/classifications.json \
  --associations artifacts/associate/run1/ticket_associations.json \
  --tickets-dir artifacts/ingest/run1/normalized/tickets \
  --taxonomy config/value_streams/taxonomy.yaml \
  --requirements fixtures/requirements/sample_requirements.json \
  --state-dir artifacts/state \
  --classification-config path/to/classification_config.yaml \
  --retrieval-config config/retrieve/retrieval.example.yaml \
  --semantic-weight 0.1 \
  --output-dir artifacts/retrieve/run1
```

Flags:

- **`--classification-config`** — optional `ClassificationConfig` (keyword weights, exclude penalties, optional semantic blend for the taxonomy leg).
- **`--retrieval-config`** — optional `RetrievalConfig` (blend weights, `top_k_candidates`, secondary inclusion, freshness multipliers).
- **`--semantic-weight`** — overrides `ClassificationConfig.semantic_weight` for the retrieval scoring leg (ticket–requirement cosine).
- **`--state-dir`** — if omitted, freshness multipliers assume unknown state / no stale snapshot comparison.

## Outputs

- `evidence_packets.json` — list of `EvidencePacket` objects.
- `evidence_packets_summary.md` — per-requirement tables and rationale columns.

## Interpretation

- **`freshness_status` on a candidate:** `missing_ticket_json` means the ticket appeared in associations but not in `--tickets-dir` (export drift). `absent_from_export` comes from `TicketProcessingState`. `unknown` means no per-ticket state file.
- **`freshness_summary`:** roll-up counts inside the packet; `tickets_stale_snapshot` counts candidates whose `last_seen_snapshot_id` differs from the global reference snapshot when both are present.
- **Secondary streams:** With `include_secondary_streams: true`, tickets associated with `secondary_value_streams` are eligible; set `false` to restrict to the primary stream only.

## Operational notes

- Re-run when classifications, associations, tickets, or state change; retrieval is not triggered by `detect run` in Phase 6.
- Keep taxonomy and config versions aligned across classify, associate, and retrieve for comparable scores.
