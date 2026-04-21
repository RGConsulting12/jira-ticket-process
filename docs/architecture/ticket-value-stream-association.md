# Ticket ↔ value stream association

Phase 5 adds a **batch, deterministic** step that scopes normalized `JiraTicket` records to value stream slices using:

1. **Explicit rules** over Jira-derived metadata (labels, components, project key, custom fields, optional relationship hints on `JiraRelationships.value_stream_association_ids`).
2. **Inferred scoring** that reuses the same taxonomy profiles and scoring knobs as requirement classification (keywords, synonyms, includes/excludes, exemplar phrases and ticket patterns, optional bag-of-words cosine blend via `ClassificationConfig.semantic_weight`).

This is **not** wired into `jira-pipeline detect run`. It is a separate CLI (`jira-pipeline associate run`) so association can be rerun or audited without coupling to change detection.

## Output contract

Results are `TicketValueStreamAssociation` records with:

| Field | Role |
| --- | --- |
| `ticket_id` | Issue key (`JiraTicket.ticket_key`). |
| `explicit_value_streams` | Streams matched by metadata rules / hints (order = discovery order). |
| `inferred_value_streams` | Top streams with positive blended score (capped). |
| `primary_value_stream` | Chosen primary when evidence is strong enough; may be withheld. |
| `candidate_value_streams` | Full ranked list with rule vs semantic breakdown. |
| `confidence` | Auditable score in \([0,1]\); semantics depend on explicit vs inferred path. |
| `needs_review` | Deterministic flag for ambiguity, conflict, or weak inference. |
| `rationale` | Human-readable explanation (deterministic strings). |
| `association_source` | `explicit_only`, `inferred_only`, `blended`, `conflicted`, `ambiguous`, or `none`. |
| `association_version` | Logical version of the merge algorithm (`associate.versioning`). |
| `matched_explicit` | Audit map of which rule groups fired. |
| `inferred_matched_features` | Feature hits for the profile used in rationale (explicit stream or top inferred). |

JSON Schema: `ticket_value_stream_association.schema.json` (via `jira-pipeline export-schemas`).

## Explicit association precedence

Resolution in `associate.explicit.resolve_explicit_associations` walks **fixed discovery order** and **accumulates** distinct value stream ids:

1. `project_key_exact` (normalized project key).
2. `label_exact` (per label, normalized).
3. `label_contains` (substring on each label).
4. `component_exact`.
5. `custom_field_contains` (stringified custom field value).
6. `relationships.value_stream_association_ids` (treated as hints; appended if not already listed).

Duplicate ids are deduplicated while preserving first-seen order. **Precedence between two different streams** is not “winner takes all”: if multiple ids are collected, the **merge layer** sets `association_source=ambiguous`, withholds `primary_value_stream`, and sets `needs_review`.

Rule configuration lives in `ExplicitAssociationRules` (YAML/JSON). Keys in exact maps are normalized to lowercase on load.

## Inferred association

`associate.inference.infer_ticket_value_streams` builds a corpus from ticket title, description, acceptance criteria, comments digest, issue type, status, labels, and components, then scores each `ValueStreamProfile` using `classify.scoring.rule_score_and_features_from_corpus` and the same optional semantic blend as requirements.

Primary selection for the inference-only path uses `pick_inference_primary` (thresholds: `min_confidence_for_primary`, `min_margin_primary_vs_runner_up`, `ambiguous_band`).

## Merge behavior (explicit + inferred)

Implemented in `associate.service.associate_ticket`:

- **0 explicit, profiles loaded:** inference-only; `association_source=inferred_only` (or `none` if no profiles).
- **1 explicit stream:** primary is set to that stream with high baseline confidence. If the top **positive** inferred stream differs, `association_source=conflicted`, confidence is capped, `needs_review=True`. If the top inferred stream matches the explicit stream, `association_source=blended`. If inference is ambiguous but agrees with explicit, rationale notes that explicit is authoritative.
- **≥2 explicit streams:** `primary_value_stream=None`, `association_source=ambiguous`, `needs_review=True`; candidates still list inferred scores for analysts.

When all combined inference scores are zero, no inferred “top” is used for conflict checks against explicit metadata (avoids arbitrary ordering).

## Artifacts

`jira-pipeline associate run` writes:

- `ticket_associations.json` — list of `TicketValueStreamAssociation` objects.
- `ticket_associations_summary.md` — table plus per-ticket rationale sections.

## Related code

- `src/jira_pipeline/associate/` — association package.
- `src/jira_pipeline/contracts/ticket_association.py` — output model.
- `src/jira_pipeline/contracts/explicit_association_rules.py` — explicit rules model.
