"""Extract digest text from Jira comment payloads when present."""

from __future__ import annotations

from typing import Any

from jira_pipeline.ingest.adf import adf_to_text


def comments_digest_from_fields(fields: dict[str, Any], *, max_comments: int = 20) -> str:
    """Build a stable digest from `fields.comment.comments` when exported."""
    comment = fields.get("comment")
    if not isinstance(comment, dict):
        return ""
    raw_comments = comment.get("comments")
    if not isinstance(raw_comments, list) or not raw_comments:
        return ""

    def created(c: dict[str, Any]) -> str:
        return str(c.get("created") or "")

    sorted_comments = sorted(
        (c for c in raw_comments if isinstance(c, dict)),
        key=created,
    )[-max_comments:]
    parts: list[str] = []
    for c in sorted_comments:
        body = c.get("body")
        if isinstance(body, str):
            text = body.strip()
        elif isinstance(body, dict):
            text = adf_to_text(body).strip()
        else:
            text = ""
        if text:
            parts.append(text)
    return "\n---\n".join(parts)
