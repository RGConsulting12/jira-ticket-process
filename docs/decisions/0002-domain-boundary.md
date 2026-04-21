# ADR 0002 — Domain boundary: Jira pipeline vs agent-skills

**Status:** Accepted  
**Date:** 2026-04-21

## Context

External repos such as [rgconsulting12/agent-skills](https://github.com/rgconsulting12/agent-skills) may ship a Python **`runtime/`** for plan execution, delegation, and run-state JSON Schemas. The Jira requirement pipeline must remain **deterministic**, **auditable**, and **domain-owned**.

## Decision

1. **Own domain contracts here:** All entities for Jira processing (`JiraTicket`, `Requirement`, `ValueStream`, `SnapshotManifest`, `ChangeRecord`, `ProcessingState`, `MappingDecision`, `EvidencePacket`) are defined **only** in `src/jira_pipeline/contracts/` with Pydantic and exported JSON Schema under `fixtures/schemas/`. They are **not** embedded in nor validated by agent-skills **plan** / **delegation** schemas.

2. **Core ETL path:** Ingestion, normalization, fingerprinting, and artifact writing run through **`jira_pipeline.ingest`** and the **`jira-pipeline ingest run`** CLI—not through runtime delegation or plan stepping.

3. **Selective reuse only:** Code or ideas from `agent-skills` may be adopted later **only** when they clearly improve validation, hooks, artifact layout, or tests, and **must be documented** (see README / ADRs / code comments). No adoption in Phases 1–2.

4. **LLM / agents:** No LLM classification or autonomous agent orchestration in Phases 1–2; `MappingMethod.llm_adjudication` exists as a forward-compatible enum value only.

## Consequences

- The pipeline can evolve versioning and migrations **without** coupling to an external runtime’s plan schema.
- If we later add human-gated operational workflows, we may **optionally** integrate a plan runner **adjacent** to—not replacing—the domain ingest path, with an ADR superseding or extending this one.

## Review

Revisit before any integration of external plan/delegation runtimes or before publishing shared schema registries across repos.
