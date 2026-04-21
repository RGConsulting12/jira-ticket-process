"""Normalize raw Jira issue JSON into :class:`JiraTicket`."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from jira_pipeline.contracts.jira_ticket import (
    IssueLinkRef,
    JiraRelationships,
    JiraTicket,
    JiraTicketMetadata,
)
from jira_pipeline.hashing import fingerprint_payload
from jira_pipeline.ingest.adf import adf_to_text, extract_description_text
from jira_pipeline.ingest.comments import comments_digest_from_fields


def _parse_dt(value: Any) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        # Jira often returns "2024-01-15T10:00:00.000+0000"
        try:
            if value.endswith("0000") and "+" in value:
                value = value[:-4] + value[-4:-2] + ":" + value[-2:]
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def _display_user(fields: dict[str, Any], key: str) -> str | None:
    u = fields.get(key)
    if isinstance(u, dict):
        return u.get("displayName") or u.get("name")
    return None


def _names(items: Any, name_key: str = "name") -> list[str]:
    if not isinstance(items, list):
        return []
    out: list[str] = []
    for it in items:
        if isinstance(it, dict) and name_key in it:
            n = it[name_key]
            if isinstance(n, str):
                out.append(n)
    return out


def _issue_key(issue: dict[str, Any]) -> str | None:
    k = issue.get("key")
    return k if isinstance(k, str) else None


def _build_issue_links(fields: dict[str, Any]) -> list[IssueLinkRef]:
    links_raw = fields.get("issuelinks")
    if not isinstance(links_raw, list):
        return []
    refs: list[IssueLinkRef] = []
    for lr in links_raw:
        if not isinstance(lr, dict):
            continue
        ltype = lr.get("type")
        type_name = ltype.get("name", "") if isinstance(ltype, dict) else ""
        if "outwardIssue" in lr and isinstance(lr["outwardIssue"], dict):
            tgt = lr["outwardIssue"].get("key")
            if isinstance(tgt, str):
                refs.append(
                    IssueLinkRef(
                        schema_version="1.0.0",
                        link_type=type_name or "unknown",
                        direction="outward",
                        target_key=tgt,
                    )
                )
        if "inwardIssue" in lr and isinstance(lr["inwardIssue"], dict):
            tgt = lr["inwardIssue"].get("key")
            if isinstance(tgt, str):
                refs.append(
                    IssueLinkRef(
                        schema_version="1.0.0",
                        link_type=type_name or "unknown",
                        direction="inward",
                        target_key=tgt,
                    )
                )
    return refs


def _subtask_keys(fields: dict[str, Any]) -> list[str]:
    st = fields.get("subtasks")
    if not isinstance(st, list):
        return []
    keys: list[str] = []
    for s in st:
        if isinstance(s, dict) and isinstance(s.get("key"), str):
            keys.append(s["key"])
    return keys


def _parent_key(fields: dict[str, Any]) -> str | None:
    p = fields.get("parent")
    if isinstance(p, dict) and isinstance(p.get("key"), str):
        return p["key"]
    return None


def _epic_key(fields: dict[str, Any], issue_links: list[IssueLinkRef]) -> str | None:
    """Infer epic issue key when Jira exposes it via parent or epic link."""
    parent = fields.get("parent")
    if isinstance(parent, dict):
        ptype = (parent.get("fields") or {}).get("issuetype") or {}
        pname = ptype.get("name", "") if isinstance(ptype, dict) else ""
        if pname and "epic" in pname.lower() and isinstance(parent.get("key"), str):
            return parent["key"]
    for lr in issue_links:
        if "epic" not in lr.link_type.lower():
            continue
        # Story → Epic is often an *outward* link whose target is the epic issue.
        if lr.direction == "outward":
            return lr.target_key
    epic_cf = fields.get("customfield_10014")
    if isinstance(epic_cf, str) and "-" in epic_cf:
        return epic_cf
    return None


KNOWN_FIELD_KEYS = frozenset(
    {
        "summary",
        "description",
        "issuetype",
        "status",
        "project",
        "priority",
        "resolution",
        "labels",
        "components",
        "fixVersions",
        "versions",
        "issuelinks",
        "subtasks",
        "parent",
        "reporter",
        "assignee",
        "creator",
        "created",
        "updated",
        "duedate",
        "resolutiondate",
        "environment",
        "statusCategory",
        "comment",
    }
)

# Common Jira Cloud/Server custom field ids for acceptance criteria (tenant-specific).
_ACCEPTANCE_FIELD_CANDIDATES = (
    "customfield_10003",
    "customfield_10046",
    "customfield_10047",
)


def _field_value_to_plain_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, dict):
        if value.get("type") == "doc" or "content" in value:
            return adf_to_text(value).strip()
        return str(value).strip()
    return str(value).strip()


def _extract_acceptance_criteria(fields: dict[str, Any]) -> tuple[str, str | None]:
    for key in _ACCEPTANCE_FIELD_CANDIDATES:
        if key in fields:
            text = _field_value_to_plain_text(fields.get(key))
            if text:
                return text, key
    for k, v in fields.items():
        if not isinstance(k, str) or k in KNOWN_FIELD_KEYS:
            continue
        if "acceptance" in k.lower():
            text = _field_value_to_plain_text(v)
            if text:
                return text, k
    return "", None


def _extract_custom_fields(
    fields: dict[str, Any], *, exclude_keys: frozenset[str] | None = None
) -> dict[str, Any]:
    exclude = exclude_keys or frozenset()
    custom: dict[str, Any] = {}
    for k, v in fields.items():
        if not isinstance(k, str):
            continue
        if k in KNOWN_FIELD_KEYS or k in exclude:
            continue
        custom[k] = _jsonable_value(v)
    return custom


def _jsonable_value(v: Any) -> Any:
    if v is None or isinstance(v, (str, int, float, bool)):
        return v
    if isinstance(v, dict):
        if "key" in v and isinstance(v["key"], str):
            return {"key": v["key"], "name": v.get("name")}
        if "name" in v and isinstance(v["name"], str):
            return v["name"]
        return {str(k): _jsonable_value(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_jsonable_value(x) for x in v[:50]]
    return str(v)[:500]


def normalize_issue(issue: dict[str, Any], *, ingest_run_id: str) -> JiraTicket:
    fields = issue.get("fields")
    if not isinstance(fields, dict):
        raise ValueError("issue.fields must be an object")

    key = _issue_key(issue)
    if not key:
        raise ValueError("issue.key is required")

    project = fields.get("project")
    project_key = project.get("key") if isinstance(project, dict) else None
    if not project_key:
        project_key = key.rsplit("-", 1)[0]

    issuetype = fields.get("issuetype")
    issue_type = issuetype.get("name", "") if isinstance(issuetype, dict) else ""

    status = fields.get("status")
    status_name = status.get("name", "") if isinstance(status, dict) else ""

    summary = fields.get("summary")
    if not isinstance(summary, str):
        summary = str(summary or "")

    description_text = extract_description_text(fields)
    acceptance_criteria_text, acceptance_field_key = _extract_acceptance_criteria(fields)
    comments_digest = comments_digest_from_fields(fields)
    exclude_cf = frozenset({acceptance_field_key}) if acceptance_field_key else frozenset()

    issue_links = _build_issue_links(fields)
    parent_key = _parent_key(fields)
    epic_key = _epic_key(fields, issue_links)

    status_cat = fields.get("statusCategory")
    status_category = status_cat.get("name") if isinstance(status_cat, dict) else None

    fix_versions = _names(fields.get("fixVersions"))

    metadata = JiraTicketMetadata(
        schema_version="1.0.0",
        priority=(fields.get("priority") or {}).get("name")
        if isinstance(fields.get("priority"), dict)
        else None,
        resolution=(fields.get("resolution") or {}).get("name")
        if isinstance(fields.get("resolution"), dict)
        else None,
        labels=list(fields["labels"]) if isinstance(fields.get("labels"), list) else [],
        components=_names(fields.get("components")),
        fix_versions=fix_versions,
        status_category=status_category,
        reporter_display_name=_display_user(fields, "reporter"),
        assignee_display_name=_display_user(fields, "assignee"),
        created=_parse_dt(fields.get("created")),
        updated=_parse_dt(fields.get("updated")),
        due_date=_parse_dt(fields.get("duedate")),
        custom_fields=_extract_custom_fields(fields, exclude_keys=exclude_cf),
    )

    relationships = JiraRelationships(
        schema_version="1.0.0",
        parent_key=parent_key,
        subtask_keys=_subtask_keys(fields),
        issue_links=issue_links,
        epic_key=epic_key,
    )

    semantic_payload = {
        "summary": summary,
        "description_text": description_text,
        "acceptance_criteria_text": acceptance_criteria_text,
        "comments_digest": comments_digest,
    }
    metadata_payload = {
        "issue_type": issue_type,
        "status": status_name,
        "project_key": project_key,
        **metadata.model_dump(mode="json"),
    }
    relationship_payload = relationships.model_dump(mode="json")

    semantic_content_fingerprint = fingerprint_payload(semantic_payload)
    metadata_fingerprint = fingerprint_payload(metadata_payload)
    relationship_fingerprint = fingerprint_payload(relationship_payload)

    jira_id = issue.get("id")
    jid = str(jira_id) if jira_id is not None else None

    from jira_pipeline.contracts.base import utc_now

    return JiraTicket(
        schema_version="1.0.0",
        ticket_key=key,
        jira_id=jid,
        project_key=project_key,
        issue_type=issue_type,
        status=status_name,
        summary=summary,
        description_text=description_text,
        acceptance_criteria_text=acceptance_criteria_text,
        comments_digest=comments_digest,
        metadata=metadata,
        relationships=relationships,
        semantic_content_fingerprint=semantic_content_fingerprint,
        metadata_fingerprint=metadata_fingerprint,
        relationship_fingerprint=relationship_fingerprint,
        raw_source=issue,
        normalized_at=utc_now(),
        ingest_run_id=ingest_run_id,
    )
