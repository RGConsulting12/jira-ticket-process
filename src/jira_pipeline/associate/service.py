"""Merge explicit rules + inferred scores into TicketValueStreamAssociation."""

from __future__ import annotations

import uuid
from pathlib import Path

from jira_pipeline.associate.explicit import resolve_explicit_associations
from jira_pipeline.associate.inference import (
    infer_ticket_value_streams,
    inferred_stream_ids_positive,
    pick_inference_primary,
)
from jira_pipeline.associate.versioning import ASSOCIATION_VERSION
from jira_pipeline.classify.service import load_classification_config
from jira_pipeline.contracts.classification_config import ClassificationConfig
from jira_pipeline.contracts.enums import AssociationSource
from jira_pipeline.contracts.explicit_association_rules import ExplicitAssociationRules
from jira_pipeline.contracts.jira_ticket import JiraTicket
from jira_pipeline.contracts.ticket_association import TicketValueStreamAssociation
from jira_pipeline.contracts.value_stream_profile import ValueStreamProfile


def associate_ticket(
    ticket: JiraTicket,
    profiles: list[ValueStreamProfile],
    rules: ExplicitAssociationRules,
    config: ClassificationConfig | None = None,
) -> TicketValueStreamAssociation:
    cfg = config or ClassificationConfig()
    explicit_streams, ex_meta = resolve_explicit_associations(ticket, rules)
    inf = infer_ticket_value_streams(ticket, profiles, cfg)
    inferred_ids = inferred_stream_ids_positive(inf, profiles)

    top_i = inf.sorted_indices[0] if profiles else 0
    top_feats = (
        {k: list(v) for k, v in inf.feature_sets[top_i].items()} if profiles and inf.feature_sets[top_i] else {}
    )

    primary: str | None = None
    confidence = 0.0
    needs_review = False
    rationale_parts: list[str] = []
    source = AssociationSource.NONE
    candidates = list(inf.candidates)

    if len(explicit_streams) >= 2:
        primary = None
        needs_review = True
        source = AssociationSource.AMBIGUOUS
        rationale_parts.append(
            "Multiple explicit value streams from metadata rules; primary withheld."
        )
        _inf_primary, _inf_review, inf_conf, inf_rat, _sec = pick_inference_primary(
            inf, profiles, cfg
        )
        if ex_meta:
            rationale_parts.append(f"Explicit rule groups: {', '.join(sorted(ex_meta.keys()))}.")
        rationale_parts.extend(inf_rat)
        confidence = inf_conf
    elif len(explicit_streams) == 1:
        ev = explicit_streams[0]
        _, inf_review, inf_conf, inf_rat, _sec = pick_inference_primary(
            inf, profiles, cfg
        )
        top_inf_id: str | None = None
        if profiles and inf.combined and max(inf.combined) > 0.0:
            top_inf_id = profiles[inf.sorted_indices[0]].value_stream_id
        primary = ev
        source = AssociationSource.EXPLICIT_ONLY
        confidence = 0.92
        needs_review = False
        rationale_parts.append(f"Explicit metadata maps to {ev}.")
        if top_inf_id and top_inf_id != ev:
            needs_review = True
            source = AssociationSource.CONFLICTED
            confidence = min(confidence, inf_conf, 0.55)
            rationale_parts.append(
                f"Inference top candidate {top_inf_id} differs from explicit {ev}; needs review."
            )
            rationale_parts.extend(inf_rat)
        elif top_inf_id == ev:
            source = AssociationSource.BLENDED
            rationale_parts.append("Explicit stream matches top inferred candidate.")
        elif inf_review:
            rationale_parts.append("Inference ambiguous but explicit stream is authoritative.")
        idx_ev = next((i for i, p in enumerate(profiles) if p.value_stream_id == ev), None)
        if idx_ev is not None and inf.feature_sets[idx_ev]:
            top_feats = {k: list(v) for k, v in inf.feature_sets[idx_ev].items()}
    else:
        primary, needs_review, confidence, rationale_parts, _sec = pick_inference_primary(
            inf, profiles, cfg
        )
        source = (
            AssociationSource.INFERRED_ONLY if profiles else AssociationSource.NONE
        )
        if not profiles:
            rationale_parts.append("No profiles loaded.")

    rationale = " ".join(rationale_parts).strip()

    return TicketValueStreamAssociation(
        schema_version="1.0.0",
        association_id=f"assoc-{uuid.uuid4().hex[:12]}",
        ticket_id=ticket.ticket_key,
        explicit_value_streams=explicit_streams,
        inferred_value_streams=inferred_ids,
        primary_value_stream=primary,
        candidate_value_streams=candidates,
        confidence=confidence,
        needs_review=needs_review,
        rationale=rationale or "No rationale generated.",
        association_source=source,
        association_version=ASSOCIATION_VERSION,
        matched_explicit=ex_meta,
        inferred_matched_features=top_feats,
    )


def associate_tickets_batch(
    tickets: list[JiraTicket],
    profiles: list[ValueStreamProfile],
    rules: ExplicitAssociationRules,
    config: ClassificationConfig | None = None,
) -> list[TicketValueStreamAssociation]:
    return [associate_ticket(t, profiles, rules, config) for t in tickets]


def load_association_config(path: Path | None) -> ClassificationConfig:
    """Alias: association reuses ClassificationConfig for inference weights/thresholds."""
    return load_classification_config(path)
