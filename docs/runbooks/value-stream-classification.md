# Runbook: value stream classification

## Prerequisites

- `pip install -e .` (includes PyYAML)
- Taxonomy file: YAML or JSON (list or `{ value_streams: [...] }`)
- Requirements file: JSON list or `{ requirements: [...] }`

## Classify a batch

```bash
jira-pipeline classify run \
  --taxonomy config/value_streams/taxonomy.yaml \
  --requirements fixtures/requirements/sample_requirements.json \
  --output-dir artifacts/classify/run1
```

## Optional threshold file

```bash
jira-pipeline classify run \
  -t config/value_streams/taxonomy.yaml \
  -r fixtures/requirements/sample_requirements.json \
  -o artifacts/classify/run2 \
  -c fixtures/classification/strict_review.yaml
```

## Optional semantic blend

Rules-only (default) uses `semantic_weight: 0` in config. Override from CLI:

```bash
jira-pipeline classify run \
  -t config/value_streams/taxonomy.yaml \
  -r fixtures/requirements/sample_requirements.json \
  -o artifacts/classify/run3 \
  --semantic-weight 0.35
```

Semantic similarity is **token cosine** over requirement vs profile text (deterministic, no external embeddings).

## Outputs

| Artifact | Purpose |
|----------|---------|
| `classifications.json` | Machine-readable full results |
| `classifications_summary.md` | Analyst table + rationale snippets |

## Interpreting `needs_review`

- **`true` with `primary_value_stream: null`:** Do not treat as final; use `candidate_value_streams` for manual or downstream adjudication.
- **`false`:** Primary and secondaries meet configured margins and confidence.

## Taxonomy hygiene

- Keep `excludes` tight to suppress cross-stream false positives (e.g. marketing vs platform).
- Use `exemplar_ticket_patterns` with `*` / `?` sparingly; overly broad patterns inflate scores.

## Not integrated yet

- Automatic trigger after `detect run` (future wiring).
- Embedding models or LLM layers (explicitly out of Phase 4 guardrails).
