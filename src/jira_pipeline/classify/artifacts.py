"""Write classification JSON + markdown summaries."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jira_pipeline.contracts.requirement_classification import RequirementClassification


def _json_default(o: Any) -> Any:
    if hasattr(o, "isoformat"):
        return o.isoformat()
    raise TypeError(type(o))


def write_classification_artifacts(
    output_dir: Path,
    results: list[RequirementClassification],
) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "classifications.json"
    md_path = output_dir / "classifications_summary.md"
    json_path.write_text(
        json.dumps([r.model_dump(mode="json") for r in results], indent=2, default=_json_default) + "\n",
        encoding="utf-8",
    )
    md_path.write_text(_render_markdown(results), encoding="utf-8")
    return json_path, md_path


def _render_markdown(results: list[RequirementClassification]) -> str:
    lines = [
        "# Requirement classifications",
        "",
        "| requirement_id | primary | confidence | needs_review | top candidates |",
        "| --- | --- | --- | --- | --- |",
    ]
    for r in results:
        top = ", ".join(
            f"{c.value_stream_id}:{c.score:.2f}" for c in r.candidate_value_streams[:3]
        )
        lines.append(
            f"| {r.requirement_id} | {r.primary_value_stream or '—'} | {r.confidence:.3f} | "
            f"{'yes' if r.needs_review else 'no'} | {top} |"
        )
    lines.extend(["", "## Rationale snippets", ""])
    for r in results:
        lines.append(f"### {r.requirement_id}")
        lines.append(r.rationale)
        lines.append("")
    return "\n".join(lines)
