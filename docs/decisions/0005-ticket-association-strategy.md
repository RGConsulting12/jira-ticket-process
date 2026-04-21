# ADR 0005 — Ticket ↔ value stream association

## Status

Accepted — Phase 5 (2026-04-21).

## Context

Requirements can be classified to value streams in a separate batch step. Before retrieving candidate Jira tickets for a requirement, tickets themselves need a **deterministic, auditable** association to value streams so retrieval can be scoped (slices) without ad-hoc queries.

Constraints from program guardrails:

- No agents or runtime delegation; no `agent-skills` as a code dependency.
- Jira domain logic stays in `jira_pipeline`.
- Change detection remains decoupled from association in this phase.
- Requirement classification and ticket association remain **separate CLI flows** sharing taxonomy and configurable scoring only.

## Decision

1. **Contract:** Introduce `TicketValueStreamAssociation` with explicit vs inferred streams, ranked candidates, `association_source`, `association_version`, confidence, `needs_review`, and rationale fields suitable for JSON + markdown artifacts.

2. **Explicit path:** Support configurable rules over normalized ticket metadata (`ExplicitAssociationRules`): exact maps for project key, labels, components; substring rules for labels and custom fields; append relationship hints from `JiraRelationships.value_stream_association_ids`. Multiple distinct explicit streams **do not** pick a primary automatically; they surface as `ambiguous` with primary withheld.

3. **Inferred path:** Reuse `ValueStreamProfile` and the same scoring / optional semantic blend as requirement classification (`ClassificationConfig`, `semantic_weight`), operating on a ticket-derived corpus (title, description, acceptance criteria, comments digest, select metadata).

4. **Merge rules:**
   - Single explicit stream is authoritative for `primary_value_stream` unless inference produces a **positive-score** top candidate that disagrees → `conflicted` + review + capped confidence.
   - When explicit matches top inference → `blended`.
   - Multiple explicit streams → `ambiguous`, primary withheld.
   - No explicit streams → inference-only primary selection with the same margin / confidence gates as classification.

5. **Delivery:** `jira-pipeline associate run` writes JSON and markdown artifacts. **No integration** with `detect run` in Phase 5.

## Consequences

- Positive: Analysts get reproducible associations and clear audit fields (`matched_explicit`, candidate scores).
- Positive: Taxonomy investment is shared between requirement classification and ticket association.
- Tradeoff: Explicit multi-hit ambiguity requires human or policy resolution; the pipeline intentionally does not guess a primary in that case.
- Tradeoff: Semantic blend is optional and modular; teams can run with `semantic_weight=0` for fully lexical/rule-driven behavior.

## Alternatives considered

- **Single merged CLI with detect:** Rejected for Phase 5 to keep change detection fast and association rerunnable on different rule sets.
- **Embedding / LLM adjudication:** Out of scope; would break determinism and guardrails without a separate ADR.
- **Always prefer inference over labels:** Rejected; many Jira programs encode governance in labels/components; explicit path must remain first-class.
