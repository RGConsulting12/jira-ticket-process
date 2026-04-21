"""Tokenization and text helpers for classification."""

from __future__ import annotations

import re
from collections import Counter


def normalize_whitespace(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip())


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def token_set(text: str) -> set[str]:
    return set(tokenize(text))


def jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union if union else 0.0


def bow_cosine(text_a: str, text_b: str) -> float:
    """Cosine similarity over raw token counts (deterministic, no IDF)."""
    ta, tb = tokenize(text_a), tokenize(text_b)
    if not ta or not tb:
        return 0.0
    ca, cb = Counter(ta), Counter(tb)
    common = set(ca.keys()) & set(cb.keys())
    dot = sum(ca[t] * cb[t] for t in common)
    na = sum(v * v for v in ca.values()) ** 0.5
    nb = sum(v * v for v in cb.values()) ** 0.5
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)
