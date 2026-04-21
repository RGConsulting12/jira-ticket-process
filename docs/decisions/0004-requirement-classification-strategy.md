# ADR 0004 — Requirement classification strategy

**Status:** Accepted  
**Date:** 2026-04-21

## Context

Requirements must be mapped to **value streams** to narrow Jira retrieval. The solution must be **deterministic**, **inspectable**, and **decoupled** from agent-skills runtimes, autonomous agents, and Phase 3 detect orchestration.

## Decision

1. **Taxonomy contract:** Introduce `ValueStreamProfile` (structured includes/excludes/keywords/synonyms/exemplars) loaded from **JSON/YAML** under user control (`config/` or fixtures).

2. **Requirement contract:** Harden `Requirement` with `text` (alias `body`), `source_document`, `section`/`subsection`, `context_window`, and `keywords`.

3. **Baseline scoring:** Weighted rule overlap + exclude penalties + Jaccard overlap on name/description tokens + exemplar phrase/pattern matching.

4. **Optional semantic aid:** Configurable `semantic_weight` blending in **token cosine similarity** between requirement corpus and profile corpus—no external embedding service, no new mandatory dependencies.

5. **Review policy:** If confidence/margin/ambiguity thresholds fail, **do not emit a primary value stream** (`null`); always retain ranked candidates.

6. **Artifacts:** JSON + markdown written by a dedicated CLI (`jira-pipeline classify run`), not embedded in detect output (integration deferred).

## Alternatives considered

- **LLM classification:** Rejected for Phase 4 per guardrails; enum placeholder `MappingMethod.llm_adjudication` remains for future phases.
- **Mandatory embeddings / sklearn:** Rejected to keep dependency surface small; cosine over tokens is sufficient for an optional signal.
- **Tight coupling to detect:** Rejected to keep classification independently testable and batchable.

## Consequences

- Taxonomy quality directly drives precision/recall; organizations must maintain profiles.
- `min_confidence_for_primary` applies to blended scores where the top rule component is min-max normalized; extreme configs may rarely suppress primaries—operational tuning documented in the runbook.

## Review

Revisit when adding embedding providers, persistent classification stores, or detect pipeline integration.
