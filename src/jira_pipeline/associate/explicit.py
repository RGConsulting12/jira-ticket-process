"""Resolve explicit value streams from JiraTicket + rules."""

from __future__ import annotations

from jira_pipeline.contracts.explicit_association_rules import ExplicitAssociationRules
from jira_pipeline.contracts.jira_ticket import JiraTicket


def resolve_explicit_associations(
    ticket: JiraTicket,
    rules: ExplicitAssociationRules,
) -> tuple[list[str], dict[str, list[str]]]:
    """
    Return deduped value stream ids and audit map.

    **Precedence (documentation):** all matching rules append to the explicit set in
    discovery order (project → label exact → label contains → component → custom field →
    relationship hints). Multiple ids may co-exist; the merge layer flags ``needs_review``
    when |explicit| > 1. More specific rules can be ordered first in YAML if needed.
    """
    found: list[str] = []
    matched: dict[str, list[str]] = {}

    def add(vs: str, key: str, detail: str) -> None:
        if vs not in found:
            found.append(vs)
        matched.setdefault(key, []).append(detail)

    pk = ticket.project_key.strip().lower()
    if pk in rules.project_key_exact:
        add(rules.project_key_exact[pk], "project_key_exact", ticket.project_key)

    for lab in ticket.metadata.labels:
        lk = lab.strip().lower()
        if lk in rules.label_exact:
            add(rules.label_exact[lk], "label_exact", lab)

    for rule in rules.label_contains:
        sub = rule.substring.strip().lower()
        if not sub:
            continue
        for lab in ticket.metadata.labels:
            if sub in lab.lower():
                add(rule.value_stream_id, "label_contains", f"{lab}:{rule.substring}")

    for comp in ticket.metadata.components:
        ck = comp.strip().lower()
        if ck in rules.component_exact:
            add(rules.component_exact[ck], "component_exact", comp)

    for rule in rules.custom_field_contains:
        raw = ticket.metadata.custom_fields.get(rule.field_id)
        blob = "" if raw is None else str(raw).lower()
        sub = rule.substring.strip().lower()
        if sub and sub in blob:
            add(rule.value_stream_id, f"custom_field:{rule.field_id}", rule.substring)

    for vsid in ticket.relationships.value_stream_association_ids:
        if vsid not in found:
            found.append(vsid)
        matched.setdefault("relationship_hint", []).append(vsid)

    return found, matched
