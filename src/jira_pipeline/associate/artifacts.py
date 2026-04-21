"""Ticket association JSON + markdown artifacts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jira_pipeline.contracts.ticket_association import TicketValueStreamAssociation


def _json_default(o: Any) -> Any:
    if hasattr(o, "isoformat"):
        return o.isoformat()
    raise TypeError(type(o))


def write_association_artifacts(
    output_dir: Path,
    results: list[TicketValueStreamAssociation],
) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "ticket_associations.json"
    md_path = output_dir / "ticket_associations_summary.md"
    json_path.write_text(
        json.dumps(
            [r.model_dump(mode="json") for r in results],
            indent=2,
            default=_json_default,
        )
        + "\n",
        encoding="utf-8",
    )
    md_path.write_text(_markdown(results), encoding="utf-8")
    return json_path, md_path


def _markdown(results: list[TicketValueStreamAssociation]) -> str:
    lines = [
        "# Ticket ↔ value stream associations",
        "",
        "| ticket_id | primary | source | confidence | needs_review | explicit | top candidates |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in results:
        top = ", ".join(
            f"{c.value_stream_id}:{c.score:.2f}" for c in r.candidate_value_streams[:3]
        )
        ex = ",".join(r.explicit_value_streams) or "—"
        lines.append(
            f"| {r.ticket_id} | {r.primary_value_stream or '—'} | {r.association_source.value} | "
            f"{r.confidence:.3f} | {'yes' if r.needs_review else 'no'} | {ex} | {top} |"
        )
    lines.extend(["", "## Rationale", ""])
    for r in results:
        lines.append(f"### {r.ticket_id}")
        lines.append(r.rationale)
        lines.append("")
    return "\n".join(lines)
