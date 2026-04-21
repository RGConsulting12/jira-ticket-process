"""Build classifier text from a normalized Jira ticket."""

from __future__ import annotations

import json
from typing import Any

from jira_pipeline.classify.textutils import normalize_whitespace
from jira_pipeline.contracts.jira_ticket import JiraTicket


def _stringify_custom(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, str):
        return v
    if isinstance(v, dict):
        if "name" in v:
            return str(v.get("name", ""))
        if "key" in v:
            return str(v.get("key", ""))
        return json.dumps(v, sort_keys=True)
    if isinstance(v, list):
        return " ".join(_stringify_custom(x) for x in v[:20])
    return str(v)


def ticket_association_corpus(ticket: JiraTicket) -> str:
    """Lowercased corpus for keyword / include / exclude / exemplar phrase matching."""
    parts = [
        ticket.summary,
        ticket.description_text,
        ticket.acceptance_criteria_text,
        ticket.comments_digest,
        ticket.issue_type,
        ticket.status,
        ticket.project_key,
        " ".join(ticket.metadata.labels),
        " ".join(ticket.metadata.components),
        ticket.metadata.priority or "",
        ticket.metadata.resolution or "",
    ]
    for _k, v in sorted(ticket.metadata.custom_fields.items()):
        parts.append(_stringify_custom(v))
    return normalize_whitespace(" ".join(p for p in parts if p)).lower()


def ticket_pattern_line(ticket: JiraTicket) -> str:
    """Line for exemplar ticket patterns (key + summary + description)."""
    return normalize_whitespace(
        f"{ticket.ticket_key} {ticket.summary} {ticket.description_text}"
    ).lower()
