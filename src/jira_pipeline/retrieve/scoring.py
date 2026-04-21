"""Deterministic requirement ↔ ticket retrieval scoring."""

from __future__ import annotations

from jira_pipeline.associate.corpus import ticket_association_corpus, ticket_pattern_line
from jira_pipeline.classify.scoring import (
    requirement_corpus,
    rule_score_and_features,
    rule_score_and_features_from_corpus,
)
from jira_pipeline.classify.textutils import bow_cosine, jaccard, token_set
from jira_pipeline.contracts.classification_config import ClassificationConfig
from jira_pipeline.contracts.jira_ticket import JiraTicket
from jira_pipeline.contracts.requirement import Requirement
from jira_pipeline.contracts.retrieval_config import RetrievalConfig
from jira_pipeline.contracts.ticket_association import TicketValueStreamAssociation
from jira_pipeline.contracts.value_stream_profile import ValueStreamProfile


def association_strength(assoc: TicketValueStreamAssociation, stream_id: str) -> float:
    for c in assoc.candidate_value_streams:
        if c.value_stream_id == stream_id:
            return float(c.score)
    return 0.0


def _weight_norm(rcfg: RetrievalConfig) -> float:
    s = rcfg.weight_keyword_jaccard + rcfg.weight_taxonomy_alignment + rcfg.weight_association
    return s if s > 0 else 1.0


def blend_base_scores(
    keyword_overlap: float,
    taxonomy_alignment: float,
    association: float,
    rcfg: RetrievalConfig,
) -> float:
    w = _weight_norm(rcfg)
    return (
        rcfg.weight_keyword_jaccard * keyword_overlap
        + rcfg.weight_taxonomy_alignment * taxonomy_alignment
        + rcfg.weight_association * association
    ) / w


def score_req_ticket_for_stream(
    req: Requirement,
    ticket: JiraTicket | None,
    profile: ValueStreamProfile,
    assoc: TicketValueStreamAssociation,
    stream_id: str,
    clf_cfg: ClassificationConfig,
    rcfg: RetrievalConfig,
) -> tuple[float, float, float, float, float | None, dict[str, list[str]], str]:
    """
    Return base_score (before freshness), keyword_overlap, taxonomy_alignment,
    association_strength, semantic_similarity, matched_features, rationale_stub.
    """
    req_corpus = requirement_corpus(req)
    req_tokens = token_set(req_corpus)
    if ticket is not None:
        t_corpus = ticket_association_corpus(ticket)
        t_pat = ticket_pattern_line(ticket)
    else:
        t_corpus = ""
        t_pat = ""

    kw = jaccard(req_tokens, token_set(t_corpus))

    raw_r, feat_r = rule_score_and_features(req, profile, clf_cfg)
    raw_t, feat_t = rule_score_and_features_from_corpus(t_corpus, t_pat, profile, clf_cfg)
    mx = max(raw_r, raw_t, 1e-9)
    tax = min(1.0, 0.5 * (raw_r / mx) + 0.5 * (raw_t / mx))

    assoc_s = min(1.0, max(0.0, association_strength(assoc, stream_id)))

    base = blend_base_scores(kw, tax, assoc_s, rcfg)
    sem: float | None = None
    if rcfg.semantic_weight > 0.0 and t_corpus:
        sem = bow_cosine(req_corpus, t_corpus)
        base = (1.0 - rcfg.semantic_weight) * base + rcfg.semantic_weight * sem

    base = min(1.0, max(0.0, base))

    matched: dict[str, list[str]] = {}
    for k, v in (feat_r or {}).items():
        matched[f"req_{k}"] = list(v)
    for k, v in (feat_t or {}).items():
        matched[f"ticket_{k}"] = list(v)

    rationale = (
        f"kw_jaccard={kw:.3f} tax_align={tax:.3f} assoc={assoc_s:.3f}"
        + (f" sem_cos={sem:.3f}" if sem is not None else "")
    )
    return base, kw, tax, assoc_s, sem, matched, rationale
