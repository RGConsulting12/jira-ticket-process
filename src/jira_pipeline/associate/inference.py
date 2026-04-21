"""Infer value stream scores for a ticket (rules + optional semantic blend)."""

from __future__ import annotations

from dataclasses import dataclass

from jira_pipeline.associate.corpus import ticket_association_corpus, ticket_pattern_line
from jira_pipeline.classify.scoring import profile_rule_corpus, rule_score_and_features_from_corpus
from jira_pipeline.classify.textutils import bow_cosine
from jira_pipeline.contracts.classification_config import ClassificationConfig
from jira_pipeline.contracts.jira_ticket import JiraTicket
from jira_pipeline.contracts.requirement_classification import CandidateValueStreamScore
from jira_pipeline.contracts.value_stream_profile import ValueStreamProfile


@dataclass
class TicketInferenceResult:
    combined: list[float]
    sorted_indices: list[int]
    candidates: list[CandidateValueStreamScore]
    feature_sets: list[dict[str, list[str]]]
    rule_norms: list[float]
    sem_scores: list[float]


def infer_ticket_value_streams(
    ticket: JiraTicket,
    profiles: list[ValueStreamProfile],
    config: ClassificationConfig,
) -> TicketInferenceResult:
    """Score each profile; same blend semantics as requirement classification."""
    n = len(profiles)
    w = config.semantic_weight
    corpus = ticket_association_corpus(ticket)
    pattern_line = ticket_pattern_line(ticket)

    raw_rules: list[float] = []
    feature_sets: list[dict[str, list[str]]] = []
    sem_scores: list[float] = []

    for p in profiles:
        r, feat = rule_score_and_features_from_corpus(corpus, pattern_line, p, config)
        raw_rules.append(r)
        feature_sets.append(feat)
        sem_scores.append(bow_cosine(corpus, profile_rule_corpus(p)) if w > 0 else 0.0)

    max_rule = max(raw_rules) if raw_rules else 0.0
    if max_rule <= 0:
        rule_norms = [0.0] * n
    else:
        rule_norms = [r / max_rule for r in raw_rules]

    combined = [(1.0 - w) * rule_norms[i] + w * sem_scores[i] for i in range(n)]

    sorted_indices = sorted(
        range(n),
        key=lambda i: (-combined[i], profiles[i].value_stream_id),
    )

    candidates: list[CandidateValueStreamScore] = []
    for rank, idx in enumerate(sorted_indices, start=1):
        candidates.append(
            CandidateValueStreamScore(
                schema_version="1.0.0",
                value_stream_id=profiles[idx].value_stream_id,
                score=round(float(combined[idx]), 6),
                rule_score=round(float(rule_norms[idx]), 6),
                semantic_score=round(float(sem_scores[idx]), 6) if w > 0 else None,
                rank=rank,
            )
        )

    return TicketInferenceResult(
        combined=combined,
        sorted_indices=sorted_indices,
        candidates=candidates,
        feature_sets=feature_sets,
        rule_norms=rule_norms,
        sem_scores=sem_scores,
    )


def pick_inference_primary(
    inf: TicketInferenceResult,
    profiles: list[ValueStreamProfile],
    config: ClassificationConfig,
) -> tuple[str | None, bool, float, list[str], list[str]]:
    """Return primary, needs_review, confidence, rationale parts, secondaries (inferred path)."""
    n = len(profiles)
    sorted_indices = inf.sorted_indices
    combined = inf.combined
    rationale_parts: list[str] = []
    secondaries: list[str] = []

    if n == 0 or max(combined) <= 0.0:
        return None, True, 0.0, ["All combined scores are zero."], []

    top_i = sorted_indices[0]
    second_i = sorted_indices[1] if n > 1 else top_i
    c0 = combined[top_i]
    c1 = combined[second_i] if n > 1 else 0.0
    gap = (c0 - c1) if n > 1 else 1.0

    needs_review = False
    confidence = round(float(c0), 6)

    if confidence < config.min_confidence_for_primary:
        needs_review = True
        rationale_parts.append(
            f"Top score {confidence:.3f} < min_confidence_for_primary "
            f"{config.min_confidence_for_primary:.3f}."
        )
    if n > 1 and gap < config.min_margin_primary_vs_runner_up:
        needs_review = True
        rationale_parts.append(
            f"Margin {gap:.3f} < min_margin_primary_vs_runner_up "
            f"{config.min_margin_primary_vs_runner_up:.3f}."
        )
    if n > 1 and gap < config.ambiguous_band:
        needs_review = True
        rationale_parts.append(
            f"Gap {gap:.3f} within ambiguous_band {config.ambiguous_band:.3f}."
        )

    primary: str | None = None
    if not needs_review:
        primary = profiles[top_i].value_stream_id
        rationale_parts.append(
            f"Inferred primary {primary} (score={confidence:.3f}, margin={gap:.3f})."
        )
        for idx in sorted_indices[1:]:
            if len(secondaries) >= config.max_secondary_streams:
                break
            if combined[idx] >= c0 * config.secondary_min_score_ratio:
                secondaries.append(profiles[idx].value_stream_id)
    else:
        rationale_parts.append("Inferred primary withheld; see candidate_value_streams.")

    return primary, needs_review, confidence, rationale_parts, secondaries


def inferred_stream_ids_positive(
    inf: TicketInferenceResult,
    profiles: list[ValueStreamProfile],
    *,
    max_ids: int = 5,
) -> list[str]:
    ids: list[str] = []
    for idx in inf.sorted_indices:
        if inf.combined[idx] <= 0:
            continue
        ids.append(profiles[idx].value_stream_id)
        if len(ids) >= max_ids:
            break
    return ids
