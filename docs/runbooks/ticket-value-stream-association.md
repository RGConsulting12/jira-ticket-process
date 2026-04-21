# Runbook: ticket ↔ value stream association

## Purpose

Produce `TicketValueStreamAssociation` artifacts for normalized tickets so downstream phases can scope work by value stream before requirement-to-ticket retrieval.

## Prerequisites

- Normalized `JiraTicket` JSON files (e.g. from `jira-pipeline ingest run`, typically under `<output-dir>/normalized/tickets/*.json`).
- Value stream taxonomy YAML (same as classification), e.g. `config/value_streams/taxonomy.yaml`.
- Optional explicit rules YAML/JSON (`ExplicitAssociationRules`), e.g. `config/association/explicit_rules.example.yaml`.
- Optional `ClassificationConfig` YAML for inference thresholds / `semantic_weight` (reuses classification config loader).

## Command

```bash
jira-pipeline associate run \
  --tickets-dir artifacts/demo-run/normalized/tickets \
  --taxonomy config/value_streams/taxonomy.yaml \
  --rules config/association/explicit_rules.example.yaml \
  --config path/to/classification_config.yaml \
  --semantic-weight 0.15 \
  --output-dir artifacts/associate/run1
```

Flags:

- `--tickets-dir` — directory of `*.json` tickets (non-recursive; one ticket per file).
- `--taxonomy` — taxonomy path (YAML list or `{ value_streams: [...] }` wrapper).
- `--rules` — optional explicit association rules file.
- `--config` — optional classification config for thresholds and weights.
- `--semantic-weight` — optional override of `ClassificationConfig.semantic_weight` (0 = rules-only).
- `--output-dir` — receives `ticket_associations.json` and `ticket_associations_summary.md`.

## Interpreting results

- **`needs_review`:** Treat as a queue for human or policy follow-up; do not assume `primary_value_stream` is safe to automate against when set to true in `conflicted` or `ambiguous` cases.
- **`association_source`:**
  - `explicit_only` — metadata rules (or hints) drove the primary; no conflicting positive inference, or inference unavailable.
  - `blended` — single explicit stream reinforced by top inferred stream.
  - `conflicted` — explicit primary kept but top inference disagrees; confidence reduced.
  - `ambiguous` — multiple explicit streams; primary withheld.
  - `inferred_only` — no explicit hits; primary from inference if thresholds pass.
  - `none` — no profiles or no usable signal.

## Operational notes

- Association is **idempotent** per run inputs: same tickets + taxonomy + rules + config yield the same scores (fixed ordering, no network, no agents).
- Re-run after taxonomy or rules changes; this flow is **not** triggered by `detect run` in Phase 5.

## Troubleshooting

- **Empty `inferred_value_streams`:** Check taxonomy keywords/patterns; ensure ticket text fields are populated in normalization.
- **Too many `ambiguous`:** Narrow explicit rules (avoid overlapping labels) or enforce a single “source of truth” field via `label_exact` / custom field rules.
- **Too many `conflicted`:** Align taxonomy with labeling policy, or reduce weight on inference (`semantic_weight`) for tickets that are label-governed.
