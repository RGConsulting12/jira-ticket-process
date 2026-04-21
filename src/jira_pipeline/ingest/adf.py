"""Atlassian Document Format (ADF) to plain text (minimal)."""

from __future__ import annotations

from typing import Any


def adf_to_text(node: Any) -> str:
    """Best-effort plain text from an ADF node or JSON value."""
    if node is None:
        return ""
    if isinstance(node, str):
        return node
    if isinstance(node, dict):
        parts: list[str] = []
        if "text" in node and isinstance(node["text"], str):
            parts.append(node["text"])
        content = node.get("content")
        if isinstance(content, list):
            for child in content:
                parts.append(adf_to_text(child))
        return "".join(parts)
    if isinstance(node, list):
        return "".join(adf_to_text(x) for x in node)
    return str(node)


def extract_description_text(fields: dict[str, Any]) -> str:
    raw = fields.get("description")
    if raw is None:
        return ""
    if isinstance(raw, str):
        return raw.strip()
    if isinstance(raw, dict):
        if raw.get("type") == "doc" or "content" in raw:
            return adf_to_text(raw).strip()
        return json_if_stringify(raw)
    return str(raw).strip()


def json_if_stringify(d: dict[str, Any]) -> str:
    import json

    return json.dumps(d, sort_keys=True)
