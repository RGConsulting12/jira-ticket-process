"""Typer CLI for batch operations."""

from __future__ import annotations

import logging
from pathlib import Path

import typer
from rich.logging import RichHandler

from jira_pipeline.associate.artifacts import write_association_artifacts
from jira_pipeline.associate.rules_io import load_explicit_rules
from jira_pipeline.associate.service import associate_tickets_batch, load_association_config
from jira_pipeline.associate.tickets_io import load_tickets_from_dir
from jira_pipeline.classify.artifacts import write_classification_artifacts
from jira_pipeline.classify.requirements_io import load_requirements
from jira_pipeline.classify.service import classify_requirements_batch, load_classification_config
from jira_pipeline.classify.taxonomy import load_taxonomy
from jira_pipeline.contracts.schema_registry import write_json_schemas
from jira_pipeline.detect.run import run_detect
from jira_pipeline.ingest.batch import run_ingest
from jira_pipeline.retrieve.artifacts import write_evidence_artifacts
from jira_pipeline.retrieve.config_io import load_retrieval_config
from jira_pipeline.retrieve.io import (
    index_associations_by_ticket,
    load_associations,
    load_classifications,
)
from jira_pipeline.retrieve.service import build_evidence_packets
from jira_pipeline.state.store import load_global_processing_state, load_ticket_states

app = typer.Typer(no_args_is_help=True, help="Jira pipeline — ingest, detect, and normalization.")
ingest_app = typer.Typer(no_args_is_help=True)
detect_app = typer.Typer(no_args_is_help=True)
classify_app = typer.Typer(no_args_is_help=True)
associate_app = typer.Typer(no_args_is_help=True)
retrieve_app = typer.Typer(no_args_is_help=True)
app.add_typer(ingest_app, name="ingest")
app.add_typer(detect_app, name="detect")
app.add_typer(classify_app, name="classify")
app.add_typer(associate_app, name="associate")
app.add_typer(retrieve_app, name="retrieve")


def _setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(message)s",
        datefmt="[%X]",
        handlers=[RichHandler(rich_tracebacks=True, show_path=False)],
    )


@ingest_app.command("run")
def ingest_run(
    input_path: Path = typer.Option(..., "--input", "-i", exists=True, dir_okay=False),
    output_dir: Path = typer.Option(..., "--output-dir", "-o"),
    run_id: str | None = typer.Option(None, "--run-id"),
    snapshot_id: str | None = typer.Option(None, "--snapshot-id"),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Normalize a Jira JSON export into manifest + per-ticket JSON files."""
    _setup_logging(verbose)
    run_ingest(
        input_path=input_path,
        output_dir=output_dir,
        ingest_run_id=run_id,
        snapshot_id=snapshot_id,
    )
    typer.echo(f"Wrote artifacts under {output_dir.resolve()}")


@detect_app.command("run")
def detect_run_cmd(
    input_path: Path = typer.Option(..., "--input", "-i", exists=True, dir_okay=False),
    output_dir: Path = typer.Option(..., "--output-dir", "-o"),
    state_dir: Path = typer.Option(
        ...,
        "--state-dir",
        "-s",
        help="Directory for persisted ticket state (tickets/*.json + global_processing_state.json).",
    ),
    run_id: str | None = typer.Option(None, "--run-id"),
    snapshot_id: str | None = typer.Option(None, "--snapshot-id"),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Ingest, compare to prior state, emit changes + summary, update persisted state."""
    _setup_logging(verbose)
    res = run_detect(
        input_path=input_path,
        output_dir=output_dir,
        state_dir=state_dir,
        ingest_run_id=run_id,
        snapshot_id=snapshot_id,
    )
    typer.echo(
        f"Detect complete: snapshot={res.snapshot_id} "
        f"changes={res.changes_path} state={res.state_dir}"
    )


@classify_app.command("run")
def classify_run_cmd(
    taxonomy: Path = typer.Option(
        ...,
        "--taxonomy",
        "-t",
        exists=True,
        dir_okay=False,
        help="JSON or YAML file with value stream profiles.",
    ),
    requirements: Path = typer.Option(
        ...,
        "--requirements",
        "-r",
        exists=True,
        dir_okay=False,
        help="JSON file: list of requirements or {requirements: [...]}.",
    ),
    output_dir: Path = typer.Option(..., "--output-dir", "-o"),
    config: Path | None = typer.Option(
        None,
        "--config",
        "-c",
        help="Optional YAML ClassificationConfig thresholds.",
    ),
    semantic_weight: float | None = typer.Option(
        None,
        "--semantic-weight",
        help="Override semantic blend weight (0–1); 0 = rules only.",
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Classify requirements against a value stream taxonomy (deterministic baseline + optional semantic blend)."""
    _setup_logging(verbose)
    profiles = load_taxonomy(taxonomy)
    reqs = load_requirements(requirements)
    cfg = load_classification_config(config)
    if semantic_weight is not None:
        cfg = cfg.model_copy(update={"semantic_weight": semantic_weight})
    results = classify_requirements_batch(reqs, profiles, cfg)
    json_path, md_path = write_classification_artifacts(output_dir, results)
    typer.echo(f"Wrote {json_path} and {md_path}")


@associate_app.command("run")
def associate_run_cmd(
    tickets_dir: Path = typer.Option(
        ...,
        "--tickets-dir",
        help="Directory of JiraTicket *.json (e.g. normalized/tickets/).",
    ),
    taxonomy: Path = typer.Option(
        ...,
        "--taxonomy",
        "-t",
        exists=True,
        dir_okay=False,
    ),
    output_dir: Path = typer.Option(..., "--output-dir", "-o"),
    rules: Path | None = typer.Option(
        None,
        "--rules",
        help="Optional YAML/JSON explicit association rules.",
    ),
    config: Path | None = typer.Option(
        None,
        "--config",
        "-c",
        help="Optional YAML ClassificationConfig for inference thresholds/weights.",
    ),
    semantic_weight: float | None = typer.Option(
        None,
        "--semantic-weight",
        help="Override semantic blend weight (0–1).",
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Associate normalized tickets with value streams (explicit + inferred); not wired to detect."""
    _setup_logging(verbose)
    tickets = load_tickets_from_dir(tickets_dir)
    profiles = load_taxonomy(taxonomy)
    erules = load_explicit_rules(rules)
    cfg = load_association_config(config)
    if semantic_weight is not None:
        cfg = cfg.model_copy(update={"semantic_weight": semantic_weight})
    results = associate_tickets_batch(tickets, profiles, erules, cfg)
    jpath, mpath = write_association_artifacts(output_dir, results)
    typer.echo(f"Wrote {jpath} and {mpath}")


@retrieve_app.command("run")
def retrieve_run_cmd(
    classifications: Path = typer.Option(
        ...,
        "--classifications",
        help="classifications.json from jira-pipeline classify run.",
    ),
    associations: Path = typer.Option(
        ...,
        "--associations",
        help="ticket_associations.json from jira-pipeline associate run.",
    ),
    tickets_dir: Path = typer.Option(
        ...,
        "--tickets-dir",
        help="Directory of normalized JiraTicket *.json.",
    ),
    taxonomy: Path = typer.Option(
        ...,
        "--taxonomy",
        "-t",
        exists=True,
        dir_okay=False,
    ),
    requirements: Path = typer.Option(
        ...,
        "--requirements",
        "-r",
        exists=True,
        dir_okay=False,
        help="Requirements JSON (same shape as classify run).",
    ),
    output_dir: Path = typer.Option(..., "--output-dir", "-o"),
    state_dir: Path | None = typer.Option(
        None,
        "--state-dir",
        "-s",
        help="Optional detect state dir (global_processing_state.json + tickets/*.json).",
    ),
    classification_config: Path | None = typer.Option(
        None,
        "--classification-config",
        help="Optional YAML ClassificationConfig for taxonomy rule weights / semantic blend.",
    ),
    retrieval_config: Path | None = typer.Option(
        None,
        "--retrieval-config",
        help="Optional YAML RetrievalConfig (weights, top_k, secondary inclusion).",
    ),
    semantic_weight: float | None = typer.Option(
        None,
        "--semantic-weight",
        help="Override ClassificationConfig.semantic_weight for scoring.",
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Retrieve ranked ticket candidates and write evidence packets (not wired to detect)."""
    _setup_logging(verbose)
    cl_rows = load_classifications(classifications)
    assoc_by = index_associations_by_ticket(load_associations(associations))
    tickets_list = load_tickets_from_dir(tickets_dir)
    tickets_by_key = {t.ticket_key: t for t in tickets_list}
    reqs = load_requirements(requirements)
    req_by_id = {r.requirement_id: r for r in reqs}
    profiles = load_taxonomy(taxonomy)
    clf_cfg = load_classification_config(classification_config)
    if semantic_weight is not None:
        clf_cfg = clf_cfg.model_copy(update={"semantic_weight": semantic_weight})
    rcfg = load_retrieval_config(retrieval_config)
    if state_dir is not None:
        ticket_states = load_ticket_states(state_dir)
        global_state = load_global_processing_state(state_dir)
    else:
        ticket_states = {}
        global_state = None
    packets = build_evidence_packets(
        cl_rows,
        req_by_id,
        profiles,
        assoc_by,
        tickets_by_key,
        ticket_states,
        global_state,
        clf_cfg,
        rcfg,
    )
    jpath, mpath = write_evidence_artifacts(output_dir, packets)
    typer.echo(f"Wrote {jpath} and {mpath}")


@app.command("export-schemas")
def export_schemas(
    output_dir: Path = typer.Option(
        Path("fixtures/schemas"),
        "--output-dir",
        "-o",
        help="Directory for *.schema.json files",
    ),
) -> None:
    """Emit JSON Schema files for all domain entities."""
    write_json_schemas(output_dir)
    typer.echo(f"Schemas written to {output_dir.resolve()}")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
