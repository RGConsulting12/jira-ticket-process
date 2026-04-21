# Requirement → ticket retrieval & evidence packets

Phase 6 adds a **batch, deterministic** retrieval step that connects:

- `RequirementClassification` (Phase 4)
- `TicketValueStreamAssociation` (Phase 5)
- Normalized `JiraTicket` JSON
- Optional `TicketProcessingState` + `ProcessingState` from the detect state directory (Phase 3)

It produces **`EvidencePacket`** objects with ranked **`RequirementTicketCandidate`** rows for analyst review. This is **not** wired into `jira-pipeline detect run`.

## Data flow

```mermaid
flowchart LR
  CL[classifications.json]
  AS[ticket_associations.json]
  TK[normalized tickets *.json]
  ST[state-dir tickets/*.json + global_processing_state.json]
  TX[taxonomy.yaml]
  RQ[requirements.json]
  CL --> RET[retrieve/service]
  AS --> RET
  TK --> RET
  ST --> RET
  TX --> RET
  RQ --> RET
  RET --> EP[evidence_packets.json + markdown]
```

## Candidate generation (deterministic)

For each `RequirementClassification`:

1. **Scope value streams** (`retrieve.service.scope_streams`):
   - Always include `primary_value_stream` when set.
   - If `RetrievalConfig.include_secondary_streams`, append `secondary_value_streams` up to `max_secondary_streams_for_scope` (deduped, order preserved).
   - If there is **no** primary and no scoped secondaries, fall back to the **first** `candidate_value_streams` entry with `score > 0` (sorted by `rank`, then `value_stream_id`) so weakly classified requirements still get a narrow slice.

2. **Ticket inclusion:** For each scoped stream `S` and each association record, include the ticket if `ticket_matches_stream(assoc, S)`:

   - `assoc.primary_value_stream == S`, or
   - `S ∈ assoc.explicit_value_streams`, or
   - `S ∈ assoc.inferred_value_streams`.

3. **Exclusions:** There is no hard exclusion by default. Tickets that appear only under out-of-scope streams are omitted. Tickets **without** normalized JSON but present in `ticket_associations.json` are still emitted with `freshness_status=missing_ticket_json` and a score penalty (configurable).

## Ranking (deterministic)

For each `(requirement, ticket, value_stream_id)` triple, `retrieve.scoring.score_req_ticket_for_stream` computes:

| Component | Meaning |
| --- | --- |
| **keyword_overlap** | Token Jaccard between requirement corpus and ticket corpus. |
| **taxonomy_alignment** | Average of normalized rule scores for requirement vs profile and ticket vs profile (`ClassificationConfig` weights). |
| **association_strength** | Score from `TicketValueStreamAssociation.candidate_value_streams` for that stream (0 if missing). |
| **semantic_similarity** | Optional `bow_cosine` between corpora when `RetrievalConfig.semantic_weight > 0`. |

**Base score:** weighted blend of keyword / taxonomy / association (`RetrievalConfig` weights, renormalized if the sum is zero).

**Freshness multipliers** (`retrieve.service._freshness_parts`):

- Missing ticket JSON → `absent_ticket_score_factor`
- No `TicketProcessingState` → `unknown_state_score_factor`
- `freshness_status == absent_from_export` → multiply by `absent_freshness_status_factor`
- `last_seen_snapshot_id != ProcessingState.last_successful_snapshot_id` (when both known) → multiply by `stale_snapshot_factor`

**Final score:** `min(1, base × freshness_multipliers)`.

**Sort key:** `(-score, ticket_id, value_stream_id)` for stable ordering.

**Top-K:** `RetrievalConfig.top_k_candidates`.

## Output contracts

- **`RequirementTicketCandidate`:** requirement/ticket/stream ids, rank, final score, score components, freshness fields, rationale, `matched_features` (prefixed `req_*` / `ticket_*` profile hit keys).
- **`EvidencePacket`:** `requirement_summary`, `value_stream_scope`, `ranked_candidates`, `candidate_count`, `packet_version`, `generated_at`, `freshness_summary` (aggregated counts), legacy `freshness` / `lineage` blocks, optional `candidate_tickets` (Phase 1 shell).

## CLI

`jira-pipeline retrieve run` — see [runbook](../runbooks/requirement-ticket-evidence.md).

## Related code

- `src/jira_pipeline/retrieve/` — retrieval package
- `src/jira_pipeline/contracts/requirement_ticket_candidate.py`
- `src/jira_pipeline/contracts/retrieval_config.py`
- `src/jira_pipeline/contracts/evidence_packet.py`
