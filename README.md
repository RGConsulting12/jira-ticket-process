# Jira ticket process

Backend pipeline for Jira export ingestion, normalization, and downstream requirement analysis (see `docs/`).

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
jira-pipeline ingest run --input fixtures/jira/sample_export.json --output-dir artifacts/demo-run

mkdir -p artifacts/state
jira-pipeline detect run \
  --input fixtures/jira/export_w1.json \
  --output-dir artifacts/detect/run1 \
  --state-dir artifacts/state

jira-pipeline classify run \
  --taxonomy config/value_streams/taxonomy.yaml \
  --requirements fixtures/requirements/sample_requirements.json \
  --output-dir artifacts/classify/demo

# After ingest, point --tickets-dir at normalized/tickets/*.json
jira-pipeline associate run \
  --tickets-dir artifacts/demo-run/normalized/tickets \
  --taxonomy config/value_streams/taxonomy.yaml \
  --rules config/association/explicit_rules.example.yaml \
  --output-dir artifacts/associate/demo

jira-pipeline retrieve run \
  --classifications artifacts/classify/demo/classifications.json \
  --associations artifacts/associate/demo/ticket_associations.json \
  --tickets-dir artifacts/demo-run/normalized/tickets \
  --taxonomy config/value_streams/taxonomy.yaml \
  --requirements fixtures/requirements/sample_requirements.json \
  --output-dir artifacts/retrieve/demo
```

## Security

Public collaboration: do **not** commit secrets or real Jira exports. See [SECURITY.md](SECURITY.md) and root `.gitignore`.

## Documentation

- [Phase 0 design](docs/phase-0-design.md)
- [Domain model](docs/architecture/domain-model.md)
- [Ingestion & normalization](docs/architecture/ingestion-normalization.md)
- [Change detection](docs/architecture/change-detection.md)
- [Requirement classifier](docs/architecture/requirement-value-stream-classifier.md)
- [Ticket ↔ value stream association](docs/architecture/ticket-value-stream-association.md)
- [Requirement → ticket retrieval](docs/architecture/requirement-ticket-retrieval.md)
- [Incremental processing runbook](docs/runbooks/incremental-processing.md)
- [Value stream classification runbook](docs/runbooks/value-stream-classification.md)
- [Ticket association runbook](docs/runbooks/ticket-value-stream-association.md)
- [Requirement–ticket evidence runbook](docs/runbooks/requirement-ticket-evidence.md)
- [ADR 0002 — Domain boundary](docs/decisions/0002-domain-boundary.md)
- [ADR 0003 — Change detection strategy](docs/decisions/0003-change-detection-strategy.md)
- [ADR 0004 — Requirement classification](docs/decisions/0004-requirement-classification-strategy.md)
- [ADR 0005 — Ticket association](docs/decisions/0005-ticket-association-strategy.md)
- [ADR 0006 — Requirement–ticket retrieval](docs/decisions/0006-requirement-ticket-retrieval-strategy.md)
