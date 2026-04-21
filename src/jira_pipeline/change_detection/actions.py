"""Deterministic downstream action routing (recorded only in Phase 3)."""

from __future__ import annotations

from jira_pipeline.contracts.enums import ChangeType, DownstreamAction


def downstream_actions_for(
    *,
    primary: ChangeType,
    semantic_changed: bool,
    metadata_changed: bool,
    relationship_changed: bool,
) -> list[DownstreamAction]:
    """Return ordered unique planned actions for later pipeline phases."""
    if primary in (ChangeType.UNCHANGED,):
        return [DownstreamAction.LAST_SEEN_ONLY]
    if primary == ChangeType.REMOVED:
        return [DownstreamAction.RECORD_REMOVAL]
    if primary in (ChangeType.NEW, ChangeType.NORMALIZATION_VERSION_MISMATCH):
        return [DownstreamAction.FULL_PROCESSING]

    actions: list[DownstreamAction] = []
    if primary == ChangeType.MULTI_CHANGED:
        if semantic_changed:
            actions.append(DownstreamAction.RE_EMBED_REINDEX)
        if metadata_changed:
            actions.append(DownstreamAction.UPDATE_REPORT_FILTERS)
        if relationship_changed:
            actions.append(DownstreamAction.RERUN_ASSOCIATIONS)
        return _dedupe_preserve(actions)

    if primary == ChangeType.SEMANTIC_CHANGED:
        return [DownstreamAction.RE_EMBED_REINDEX]
    if primary == ChangeType.METADATA_CHANGED:
        return [DownstreamAction.UPDATE_REPORT_FILTERS]
    if primary == ChangeType.RELATIONSHIP_CHANGED:
        return [DownstreamAction.RERUN_ASSOCIATIONS]

    return [DownstreamAction.FULL_PROCESSING]


def _dedupe_preserve(items: list[DownstreamAction]) -> list[DownstreamAction]:
    seen: set[DownstreamAction] = set()
    out: list[DownstreamAction] = []
    for x in items:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out
