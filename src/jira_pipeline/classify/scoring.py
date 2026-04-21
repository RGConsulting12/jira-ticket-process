"""Rule-based scoring against a single profile."""

from __future__ import annotations

import fnmatch

from jira_pipeline.classify.textutils import jaccard, normalize_whitespace, token_set
from jira_pipeline.contracts.classification_config import ClassificationConfig
from jira_pipeline.contracts.requirement import Requirement
from jira_pipeline.contracts.value_stream_profile import ValueStreamProfile


def requirement_corpus(req: Requirement) -> str:
    parts = [
        req.title,
        req.text,
        req.context_window or "",
        " ".join(req.keywords),
        req.section or "",
        req.subsection or "",
    ]
    return normalize_whitespace(" ".join(p for p in parts if p)).lower()


def profile_rule_corpus(profile: ValueStreamProfile) -> str:
    parts = [
        profile.name,
        profile.description,
        profile.business_goal,
        " ".join(profile.keywords),
        " ".join(profile.synonyms),
        " ".join(profile.includes),
        " ".join(profile.exemplar_requirement_phrases),
    ]
    return normalize_whitespace(" ".join(p for p in parts if p)).lower()


def _pattern_matches(req_line: str, pattern: str) -> bool:
    p = pattern.strip()
    if not p:
        return False
    low = req_line.lower()
    pl = p.lower()
    if any(ch in pl for ch in "*?[]"):
        return fnmatch.fnmatch(low, pl)
    return pl in low


def rule_score_and_features_from_corpus(
    corpus: str,
    pattern_line: str,
    profile: ValueStreamProfile,
    config: ClassificationConfig,
) -> tuple[float, dict[str, list[str]]]:
    """Rule score from pre-built lowercased corpus and line used for ticket-style patterns."""
    tokens = token_set(corpus)
    matched: dict[str, list[str]] = {
        "keyword_hits": [],
        "synonym_hits": [],
        "include_hits": [],
        "exemplar_hits": [],
        "pattern_hits": [],
        "exclude_hits": [],
    }
    raw = 0.0

    for kw in profile.keywords:
        k = kw.strip().lower()
        if not k:
            continue
        if k in corpus or k in tokens:
            raw += config.keyword_hit_weight
            matched["keyword_hits"].append(kw)

    for syn in profile.synonyms:
        s = syn.strip().lower()
        if not s:
            continue
        if s in corpus or s in tokens:
            raw += config.synonym_hit_weight
            matched["synonym_hits"].append(syn)

    for inc in profile.includes:
        piece = inc.strip().lower()
        if not piece:
            continue
        if piece in corpus:
            raw += config.include_hit_weight
            matched["include_hits"].append(inc)

    for phrase in profile.exemplar_requirement_phrases:
        ph = phrase.strip().lower()
        if ph and ph in corpus:
            raw += config.exemplar_phrase_weight
            matched["exemplar_hits"].append(phrase)

    pl = pattern_line.strip().lower()
    for pat in profile.exemplar_ticket_patterns:
        if _pattern_matches(pl, pat):
            raw += config.exemplar_pattern_weight
            matched["pattern_hits"].append(pat)

    nd_tokens = token_set(f"{profile.name} {profile.description} {profile.business_goal}")
    if nd_tokens:
        raw += config.name_description_weight * jaccard(tokens, nd_tokens)

    for ex in profile.excludes:
        e = ex.strip().lower()
        if e and e in corpus:
            raw *= config.exclude_penalty_factor
            matched["exclude_hits"].append(ex)

    matched = {k: v for k, v in matched.items() if v}
    return raw, matched


def rule_score_and_features(
    req: Requirement,
    profile: ValueStreamProfile,
    config: ClassificationConfig,
) -> tuple[float, dict[str, list[str]]]:
    corpus = requirement_corpus(req)
    pattern_line = f"{req.title} {req.text}".strip().lower()
    return rule_score_and_features_from_corpus(corpus, pattern_line, profile, config)
