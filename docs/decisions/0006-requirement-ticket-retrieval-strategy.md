# ADR 0006 — Requirement → ticket retrieval & evidence packets

## Status

Accepted — Phase 6 (2026-04-21).

## Context

Requirements are classified to value streams and tickets are associated to streams in **separate** batch steps. Analysts need a **deterministic, auditable** bridge from each requirement to ranked ticket candidates before any mapping decision, using the same guardrails as earlier phases (no agents, no runtime delegation, domain logic in `jira_pipeline`).

Phase 3 already persists **per-ticket freshness** (`TicketProcessingState`) and **global cursor** (`ProcessingState`); retrieval should surface those signals without coupling to `detect run`.

## Decision

1. **Inputs:** Read `classifications.json`, `ticket_associations.json`, normalized ticket JSON, requirements JSON (for text/metadata), taxonomy YAML, and optionally detect `state-dir`.

2. **Candidate generation:** Scope tickets by the requirement’s **primary** value stream and, when configured, **secondary** streams. Include a ticket for stream `S` when `S` matches the ticket’s association (`primary`, `explicit`, or `inferred` lists). If classification has no primary, use the first positive scored candidate stream as a narrow fallback slice.

3. **Ranking:** Blend **keyword overlap** (Jaccard on token sets), **taxonomy alignment** (rule scores for requirement and ticket against the scoped profile using existing `ClassificationConfig`), and **association strength** (scores from ticket association artifacts). Optionally blend in **bag-of-words cosine** between requirement and ticket corpora via `RetrievalConfig.semantic_weight` / `ClassificationConfig.semantic_weight`.

4. **Freshness:** Apply configurable multipliers for missing ticket JSON, missing state, `absent_from_export`, and snapshot mismatch vs `ProcessingState.last_successful_snapshot_id`. Record per-candidate status and rationale strings.

5. **Contracts:** Introduce `RequirementTicketCandidate` and extend `EvidencePacket` with `ranked_candidates`, `requirement_summary`, `candidate_count`, `packet_version`, `generated_at`, and `freshness_summary`. Keep legacy `candidate_tickets` for backward compatibility.

6. **Delivery:** New CLI `jira-pipeline retrieve run` writes JSON + markdown. **No** automatic hook from `detect run` in Phase 6.

## Consequences

- Positive: End-to-end traceability from requirement text to ticket candidates with explicit score components and freshness annotations.
- Positive: Reuses taxonomy and scoring knobs from classification; optional semantic leg remains modular.
- Tradeoff: Candidates depend on upstream association quality; weak associations reduce `association_strength` but do not hard-drop tickets unless out of stream scope.
- Tradeoff: Missing normalized tickets still produce rows (penalized) so drift is visible rather than silently dropped.

## Alternatives considered

- **Embedding / LLM reranking:** Rejected for this phase (non-deterministic, guardrail conflict).
- **Always require primary classification:** Rejected; fallback to top candidate stream avoids empty packets when the classifier withheld primary but emitted ranked streams.
- **Hard-drop absent tickets:** Rejected; analysts need visibility into association/export mismatch.
