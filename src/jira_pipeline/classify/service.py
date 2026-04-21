"""Requirement → value stream classification orchestration."""

from __future__ import annotations

import uuid
from pathlib import Path

import yaml

from jira_pipeline.classify.scoring import profile_rule_corpus, requirement_corpus, rule_score_and_features
from jira_pipeline.classify.textutils import bow_cosine
from jira_pipeline.classify.versioning import CLASSIFICATION_VERSION
from jira_pipeline.contracts.classification_config import ClassificationConfig
from jira_pipeline.contracts.requirement import Requirement
from jira_pipeline.contracts.requirement_classification import (
    CandidateValueStreamScore,
    RequirementClassification,
)
from jira_pipeline.contracts.value_stream_profile import ValueStreamProfile


def classify_requirement(
    req: Requirement,
    profiles: list[ValueStreamProfile],
    config: ClassificationConfig | None = None,
) -> RequirementClassification:
    """Score each profile, blend optional semantic similarity, apply thresholds."""
    cfg = config or ClassificationConfig()
    n = len(profiles)
    if n == 0:
        return RequirementClassification(
            schema_version="1.0.0",
            classification_id=f"cls-{uuid.uuid4().hex[:12]}",
            requirement_id=req.requirement_id,
            primary_value_stream=None,
            secondary_value_streams=[],
            candidate_value_streams=[],
            confidence=0.0,
            needs_review=True,
            rationale="No value stream profiles loaded.",
            matched_features={},
            classification_version=CLASSIFICATION_VERSION,
        )

    w = cfg.semantic_weight
    raw_rules: list[float] = []
    feature_sets: list[dict[str, list[str]]] = []
    sem_scores: list[float] = []
    req_corpus = requirement_corpus(req)

    for p in profiles:
        r, feat = rule_score_and_features(req, p, cfg)
        raw_rules.append(r)
        feature_sets.append(feat)
        prof_corpus = profile_rule_corpus(p)
        sem_scores.append(bow_cosine(req_corpus, prof_corpus) if w > 0 else 0.0)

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

    top_i = sorted_indices[0]
    second_i = sorted_indices[1] if n > 1 else top_i
    c0 = combined[top_i]
    c1 = combined[second_i] if n > 1 else 0.0
    gap = (c0 - c1) if n > 1 else 1.0

    needs_review = False
    rationale_parts: list[str] = []
    primary: str | None = None
    secondaries: list[str] = []

    if max(combined) <= 0.0:
        needs_review = True
        confidence = 0.0
        rationale_parts.append("All combined scores are zero.")
    else:
        confidence = round(float(c0), 6)
        if confidence < cfg.min_confidence_for_primary:
            needs_review = True
            rationale_parts.append(
                f"Top score {confidence:.3f} < min_confidence_for_primary {cfg.min_confidence_for_primary:.3f}."
            )
        if n > 1 and gap < cfg.min_margin_primary_vs_runner_up:
            needs_review = True
            rationale_parts.append(
                f"Margin {gap:.3f} < min_margin_primary_vs_runner_up "
                f"{cfg.min_margin_primary_vs_runner_up:.3f}."
            )
        if n > 1 and gap < cfg.ambiguous_band:
            needs_review = True
            rationale_parts.append(
                f"Gap {gap:.3f} within ambiguous_band {cfg.ambiguous_band:.3f}."
            )

        if not needs_review:
            primary = profiles[top_i].value_stream_id
            rationale_parts.append(
                f"Assigned primary {primary} (score={confidence:.3f}, margin={gap:.3f})."
            )
            for idx in sorted_indices[1:]:
                if len(secondaries) >= cfg.max_secondary_streams:
                    break
                if combined[idx] >= c0 * cfg.secondary_min_score_ratio:
                    secondaries.append(profiles[idx].value_stream_id)
        else:
            rationale_parts.append("Primary withheld; see candidate_value_streams for ranked options.")
            primary = None
            secondaries = []

    top_feats = {k: list(v) for k, v in feature_sets[top_i].items()} if feature_sets[top_i] else {}

    return RequirementClassification(
        schema_version="1.0.0",
        classification_id=f"cls-{uuid.uuid4().hex[:12]}",
        requirement_id=req.requirement_id,
        primary_value_stream=primary,
        secondary_value_streams=secondaries,
        candidate_value_streams=candidates,
        confidence=confidence,
        needs_review=needs_review,
        rationale=" ".join(rationale_parts),
        matched_features=top_feats,
        classification_version=CLASSIFICATION_VERSION,
    )


def classify_requirements_batch(
    requirements: list[Requirement],
    profiles: list[ValueStreamProfile],
    config: ClassificationConfig | None = None,
) -> list[RequirementClassification]:
    return [classify_requirement(r, profiles, config) for r in requirements]


def load_classification_config(path: Path | None) -> ClassificationConfig:
    if path is None or not path.is_file():
        return ClassificationConfig()
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        return ClassificationConfig()
    return ClassificationConfig.model_validate(raw)
