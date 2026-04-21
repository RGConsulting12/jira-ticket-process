"""Evidence packet JSON + markdown artifacts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jira_pipeline.contracts.evidence_packet import EvidencePacket


def _json_default(o: Any) -> Any:
    if hasattr(o, "isoformat"):
        return o.isoformat()
    raise TypeError(type(o))


def write_evidence_artifacts(
    output_dir: Path,
    packets: list[EvidencePacket],
) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "evidence_packets.json"
    md_path = output_dir / "evidence_packets_summary.md"
    json_path.write_text(
        json.dumps(
            [p.model_dump(mode="json") for p in packets],
            indent=2,
            default=_json_default,
        )
        + "\n",
        encoding="utf-8",
    )
    md_path.write_text(_markdown(packets), encoding="utf-8")
    return json_path, md_path


def _markdown(packets: list[EvidencePacket]) -> str:
    lines = [
        "# Requirement → ticket evidence packets",
        "",
        "| requirement_id | scope | candidates | packet_id |",
        "| --- | --- | --- | --- |",
    ]
    for p in packets:
        scope = ",".join(p.value_stream_scope) or "—"
        lines.append(
            f"| {p.requirement_id} | {scope} | {p.candidate_count} | {p.packet_id} |"
        )
    for p in packets:
        lines.extend(["", f"## {p.requirement_id} (`{p.packet_id}`)", ""])
        if p.requirement_summary:
            lines.append(f"**Title:** {p.requirement_summary.title}")
            lines.append("")
            if p.requirement_summary.text_preview:
                lines.append(p.requirement_summary.text_preview)
                lines.append("")
        fs = p.freshness_summary
        lines.append(
            f"**Freshness summary:** active={fs.tickets_active} absent_state={fs.tickets_absent_state} "
            f"unknown_state={fs.tickets_unknown_state} stale_snapshot={fs.tickets_stale_snapshot} "
            f"missing_json={fs.tickets_missing_json}"
        )
        lines.append("")
        lines.append("| rank | ticket | stream | score | freshness | rationale |")
        lines.append("| --- | --- | --- | --- | --- | --- |")
        for c in p.ranked_candidates:
            lines.append(
                f"| {c.rank} | {c.ticket_id} | {c.value_stream_id} | {c.score:.4f} | "
                f"{c.freshness_status} | {c.rationale} |"
            )
    return "\n".join(lines)
