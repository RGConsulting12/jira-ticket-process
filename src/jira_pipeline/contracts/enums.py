"""Domain enumerations."""

from __future__ import annotations

from enum import StrEnum


class ChangeType(StrEnum):
    NEW = "new"
    REMOVED = "removed"
    UNCHANGED = "unchanged"
    SEMANTIC_CHANGED = "semantic_changed"
    METADATA_CHANGED = "metadata_changed"
    RELATIONSHIP_CHANGED = "relationship_changed"
    MULTI_CHANGED = "multi_changed"
    NORMALIZATION_VERSION_MISMATCH = "normalization_version_mismatch"


class DownstreamAction(StrEnum):
    """Planned work for later phases; Phase 3 records only (no execution)."""

    FULL_PROCESSING = "full_processing"
    RE_EMBED_REINDEX = "re_embed_reindex"
    UPDATE_REPORT_FILTERS = "update_report_filters"
    RERUN_ASSOCIATIONS = "rerun_associations"
    LAST_SEEN_ONLY = "last_seen_only"
    RECORD_REMOVAL = "record_removal"


class MappingSubjectType(StrEnum):
    TICKET = "ticket"
    REQUIREMENT = "requirement"


class MappingMethod(StrEnum):
    METADATA_RULE = "metadata_rule"
    KEYWORD_RULE = "keyword_rule"
    EMBEDDING_SIMILARITY = "embedding_similarity"
    LLM_ADJUDICATION = "llm_adjudication"
    MANUAL_OVERRIDE = "manual_override"


class ProvenanceActor(StrEnum):
    SYSTEM = "system"
    ANALYST = "analyst"
    IMPORT = "import"


class AssociationSource(StrEnum):
    """How ticket ↔ value stream primary was chosen."""

    EXPLICIT_ONLY = "explicit_only"
    INFERRED_ONLY = "inferred_only"
    BLENDED = "blended"
    CONFLICTED = "conflicted"
    AMBIGUOUS = "ambiguous"
    NONE = "none"
