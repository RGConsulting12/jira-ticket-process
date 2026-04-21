# Requirement → value stream classifier (Phase 4)

## Role

Map **structured requirements** to **value stream taxonomy profiles** using a **deterministic baseline** (keyword, synonym, include/exclude, exemplar phrase/pattern, name/description token overlap) with an **optional semantic blend** (token-level cosine similarity). Output is **auditable JSON** plus optional **markdown** summaries—suitable for narrowing downstream Jira retrieval without coupling to detect runs or agent runtimes.

## Taxonomy: `ValueStreamProfile`

Loaded from **JSON** or **YAML** (`classify/taxonomy.py`):

| Field | Use in scoring |
|-------|----------------|
| `keywords`, `synonyms`, `includes` | Token / substring hits in requirement corpus |
| `excludes` | Multiplicative penalty per matched exclude phrase |
| `exemplar_requirement_phrases` | Substring hits |
| `exemplar_ticket_patterns` | Substring or `fnmatch` against `title` + `text` |
| `name`, `description`, `business_goal` | Jaccard overlap with requirement tokens |

Legacy **ValueStream**-shaped rows (`mission`, `anti_keywords`) are coerced when loading taxonomy.

## Requirement corpus

`Requirement` fields folded into the classifier text:

`title`, `text` (alias `body`), `context_window`, `keywords`, `section`, `subsection`.

Additional structured fields (`source_document`, etc.) support documentation and future rules but are not all scored directly unless they appear in the corpus builder.

## Scoring pipeline

1. **Rule score** (unnormalized): weighted hits minus exclude compounding (`ClassificationConfig`).
2. **Normalize rule scores** per requirement: divide by max rule score among profiles (if max &gt; 0).
3. **Semantic score** (optional): `bow_cosine(requirement_corpus, profile_rule_corpus)` when `semantic_weight > 0`.
4. **Blend**: `(1 - w) * rule_norm + w * semantic_score`.
5. **Rank** profiles by combined score (tie-break: `value_stream_id`).

## Thresholds & review

`ClassificationConfig` controls:

- `min_confidence_for_primary` — applied to **top combined score** (post blend; top normalized rule component can reach 1.0).
- `min_margin_primary_vs_runner_up` — gap between #1 and #2 combined scores.
- `ambiguous_band` — additional ambiguity flag when gap is tiny.
- `max_secondary_streams`, `secondary_min_score_ratio` — runner-ups listed only when a **primary** is assigned.

If any check fails, `needs_review=True` and **`primary_value_stream` is set to `None`** to avoid misleading assignments. Ranked candidates remain in `candidate_value_streams`.

**Note:** When two profiles tie for the top combined score, margin is zero → review + no primary.

## Output: `RequirementClassification`

- `classification_id`, `classification_version` (`classify/versioning.py`)
- `primary_value_stream`, `secondary_value_streams`
- `candidate_value_streams` (`CandidateValueStreamScore`: `score`, `rule_score`, `semantic_score`, `rank`)
- `confidence`, `needs_review`, `rationale`, `matched_features`

## Modularity

- **No dependency** on Phase 3 detect runs; invoke via CLI with taxonomy + requirements files.
- **Semantic** logic isolated in `textutils.bow_cosine` + config weight; set `semantic_weight=0` for pure rules.

## Code map

| Path | Purpose |
|------|---------|
| `classify/taxonomy.py` | Load YAML/JSON taxonomy |
| `classify/requirements_io.py` | Load requirements JSON |
| `classify/scoring.py` | Rule features + raw score |
| `classify/service.py` | Blend, threshold, build output |
| `classify/artifacts.py` | `classifications.json` + markdown |
| `contracts/value_stream_profile.py` | Taxonomy schema |
| `contracts/classification_config.py` | Thresholds / weights |
| `contracts/requirement_classification.py` | Output schema |

## Deferred

- Learned or LLM adjudication layers
- Persistent classification store keyed by detect snapshot
- Tenant-specific custom field extractors in requirements
