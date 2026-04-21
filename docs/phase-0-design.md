# Phase 0 — Repository Review and Design

**Status:** Complete (design only; no pipeline implementation in this phase)  
**Date:** 2026-04-21  
**Canonical external repo:** [rgconsulting12/agent-skills](https://github.com/rgconsulting12/agent-skills)  
**Review method:** Shallow clone from this environment succeeded (2026-04-21). Section 3 and Appendix B match that revision. The fork’s README may still mention another marketplace identifier; **this repository URL** is the one this program treats as authoritative.

---

## 1. Design summary (Phase 0)

This repository is a **greenfield** backend for deterministic Jira requirement analysis: ingest → normalize → snapshot diff → classify requirements to value streams → associate tickets → incremental reprocess → retrieval/evidence → auditable artifacts.

Phase 0 establishes that **core ingestion, normalization, hashing, indexing, and incremental updates should be plain Python services with explicit contracts** (Pydantic + JSON Schema), while **`rgconsulting12/agent-skills`** supplies **engineering workflow skills** plus an optional **Python runtime** for *plan execution, delegation, and run-state*—orthogonal to Jira domain logic.

**Conclusion:** Reuse **markdown skills and references** for process; **evaluate** `runtime/` for *operational* patterns (typed run state, JSONL trace, schema validation, deterministic stepping)—either as an **optional adjunct** (e.g. human-gated batch stages) or as **patterns to mirror**, not as a substitute for the Jira canonical model. **No Jira parsers** live in that repo.

---

## 2. Repository inventory — `jira-ticket-process`

| Item | Finding |
|------|---------|
| **VCS** | Not a git repository at review time |
| **Languages / runtime** | None yet |
| **Source layout** | Empty project directory (no `src/`, `pyproject.toml`, etc.) |
| **Existing docs** | This document only (created in Phase 0) |
| **Config / CI** | None |
| **Tests** | None |

**Implication:** All structure, dependencies, and automation are to be introduced in later phases without migration constraints.

---

## 3. External review — `rgconsulting12/agent-skills`

**Canonical URL:** [https://github.com/rgconsulting12/agent-skills](https://github.com/rgconsulting12/agent-skills)

**What it is (verified clone):** A fork of the widely circulated “production-grade agent skills” plugin that adds a substantial **`runtime/`** Python package: machine-readable **plan** validation, deterministic **orchestration** (`step` / `run`), **delegation** with review, **workspace** and **artifact** handling, **policy** narrowing (Phase 2B), **JSON Schema** definitions under `runtime/schemas/`, and **JSONL** trace logging. It still contains ~**20 markdown skills**, **agents/** personas, **hooks/**, **references/**, and **docs/** (including `docs/runtime-contract.md`).

**Primary artifact types (observed paths):**

| Category | Location | Format / notes |
|----------|----------|----------------|
| Skills | `skills/<name>/SKILL.md` (+ e.g. `idea-refine/scripts/`) | Markdown + YAML frontmatter |
| Python runtime | `runtime/` (`cli.py`, `models.py`, `orchestrator/`, `planner/`, `workspace/`, `delegation/`, `policy/`, `observability/`, `adapters/`) | Python 3, `unittest` suites under `tests/runtime_phase*` |
| JSON Schemas | `runtime/schemas/*.schema.json`, `loader.py` | Plan, task, run state, delegation, artifact, journal |
| Agent personas | `agents/*.md` | Markdown |
| Slash commands | `.claude/commands/*.md` | Claude Code |
| Hooks | `hooks/*.sh`, `hooks/hooks.json` | Session start, simplify-ignore (no SDD WebFetch cache in this tree) |
| References | `references/*.md` | Security, testing, performance, accessibility checklists |
| Docs | `docs/*.md` | Cursor setup, **runtime contract**, skill anatomy |

**Not present:** Jira/XML/JSON export parsers, `JiraTicket` / value-stream domain models, embedding pipelines, or requirement-evidence logic—the Jira pipeline **owns** those contracts here.

---

## 4. Reusable components inventory (from `rgconsulting12/agent-skills`)

**Source:** [rgconsulting12/agent-skills](https://github.com/rgconsulting12/agent-skills) (verified clone). Reuse is **selective**: engineering process and optional operational patterns, not Jira domain logic.

### 4.1 Skills (markdown) — **high fit for *development process***

Observed skill directories (each with `SKILL.md`):

`api-and-interface-design`, `browser-testing-with-devtools`, `ci-cd-and-automation`, `code-review-and-quality`, `code-simplification`, `context-engineering`, `debugging-and-error-recovery`, `deprecation-and-migration`, `documentation-and-adrs`, `frontend-ui-engineering`, `git-workflow-and-versioning`, `idea-refine`, `incremental-implementation`, `performance-optimization`, `planning-and-task-breakdown`, `security-and-hardening`, `shipping-and-launch`, `source-driven-development`, `spec-driven-development`, `test-driven-development`, `using-agent-skills`.

| Skill (examples) | Reuse for this project |
|------------------|-------------------------|
| `spec-driven-development` | Phase 1 contracts and boundaries before bulk implementation |
| `planning-and-task-breakdown` | Phases 1–9 as verifiable tasks |
| `incremental-implementation` | Vertical slices (ingest+normalize before classifier, etc.) |
| `test-driven-development` | Tests for normalization, hashing, diff, rules |
| `api-and-interface-design` | CLI I/O contracts, artifact layouts |
| `documentation-and-adrs` | Architecture, schema versioning ADRs |
| `git-workflow-and-versioning`, `ci-cd-and-automation` | Repo + CI when adopted |
| `code-review-and-quality`, `security-and-hardening` | Quality gates on *this* codebase |

**Low direct fit for Jira runtime:** `frontend-ui-engineering`, `browser-testing-with-devtools` (no product UI in scope).

### 4.2 Hooks — **developer/agent ergonomics only**

| Artifact | Role |
|----------|------|
| `hooks/session-start.sh` | Injects meta-skill into new sessions (Claude Code pattern) |
| `hooks/simplify-ignore*.sh`, `SIMPLIFY-IGNORE.md` | Ignore-rule helper |
| `hooks/hooks.json` | Declares `SessionStart` hook |

**Recommendation:** Optional for Cursor/Claude maintenance. Do **not** attach core Jira ingestion to agent session hooks.

### 4.3 Memory / state

- **`runtime/`** persists under `.agent-runtime/` (run state, logs, workspaces)—that model is **plan/delegation** oriented, not Jira snapshot lineage.
- **Takeaway:** Jira **ProcessingState**, weekly **Snapshot**s, and audit trail remain **domain-specific** stores in this repo; borrow *patterns* (append-only logs, reconciliation) if useful.

### 4.4 Orchestration — **markdown vs Python**

- This fork does **not** include `references/orchestration-patterns.md`; orchestration guidance is largely in **`runtime/`** + **`docs/runtime-contract.md`** (deterministic scheduling, approvals, delegation lifecycle).
- **Takeaway:** Jira batch steps stay a **simple deterministic pipeline** by default. The **runtime** is a possible **adjunct** for human-gated or multi-stage *operational* workflows—not the core ETL engine.

### 4.5 Logging / observability

- `runtime/observability/logger.py` (`TraceLogger`): append-only **JSONL** per `run_id`, field truncation—useful **pattern** for pipeline run logs.
- `runtime/observability/trace.py`: trace helpers aligned with the runtime.
- **Takeaway:** Either mirror this style for `artifacts/runs/<id>/events.jsonl` or adopt a shared utility if the team vendors `runtime/` as a library (decision in Phase 8/9).

### 4.6 Schema handling

- **`runtime/schemas/*.schema.json`** + `loader.py`: validation for **plans**, **tasks**, **run state**, **delegation**, **artifacts**, **journal**—not for `JiraTicket` / `Requirement`.
- **Takeaway:** **Domain** JSON Schema / Pydantic remains **Phase 1 in this repo**. Optionally reuse **validation discipline** (schema files + loader tests) from `runtime/schemas/`.

### 4.7 File processing

- `skills/idea-refine/scripts/idea-refine.sh`: bootstrap `docs/ideas` for ideation workflow only.
- **Takeaway:** Jira export parsing is still **new implementation** here (Phase 2).

### 4.8 Python `runtime/` package — **optional reuse**

| Module area | Possible use in Jira pipeline |
|-------------|-------------------------------|
| `planner/` (`dependency_graph`, `validator`) | Inspiration for **impact closure** / task ordering in incremental reprocess (Phase 6)—reimplement against our models |
| `orchestrator/` (`runner`, `retry`, `reconcile`) | Patterns for **idempotent** batch steps and recovery—not a drop-in |
| `workspace/` (`storage`, `artifacts`, `markdown_sync`) | Ideas for **artifact layout** and one-way markdown export from typed state |
| `delegation/`, `policy/` | Only if we add **human-in-the-loop** adjudication workflows with explicit review (optional; most mapping can stay deterministic + optional LLM call) |
| `runtime/cli.py` | Reference for subcommand structure; Jira CLI should remain **domain-first** (Typer) |

**Guardrail:** Do **not** force Jira entities into the runtime **plan/task** schema unless there is a clear payoff; prefer **clear domain models** and, if needed, a thin adapter that maps “pipeline stages” to a small internal DAG.

---

## 5. Gap analysis

| Need (this project) | `rgconsulting12/agent-skills` coverage | Gap / action |
|---------------------|----------------------------------------|--------------|
| Jira XML/JSON ingest | None | Implement parsers + normalization (Phase 2) |
| Canonical entities & versioning | None (runtime schemas are plan/run/delegation, not Jira) | Pydantic v2 + exported JSON Schema + `schema_version` (Phase 1) |
| Snapshot diff & fingerprints | None | Hashing strategy, change taxonomy, action matrix (Phase 3) |
| Value stream profiles & classifier | None | Profiles + rules + embeddings + optional LLM (Phase 4–5) |
| Incremental reprocessing graph | Partial (planner DAG / reconcile *patterns* only) | Domain impact graph: ticket → requirement → value stream (Phase 6) |
| Retrieval & evidence packets | None | Index + evidence markdown (Phase 7) |
| Production batch CLI | Partial (`python -m runtime.cli` for *plans*, not Jira) | Domain-first Typer CLI + config (Phase 2+); may borrow CLI ergonomics |
| Structured run / audit logs | Partial (`TraceLogger` JSONL) | Define pipeline event log format; mirror or wrap pattern (Phase 2+) |
| Test fixtures (Jira exports) | None | Synthetic + redacted samples (Phase 9) |
| Operational runbooks | Partial (skills + `runtime/README.md`) | Project-specific runbooks (Phase 9) |

---

## 6. Implementation plan (Phases 1–9 overview)

| Phase | Goal | Primary outputs |
|-------|------|-----------------|
| **1** | Core data model | Pydantic models, JSON Schema artifacts, samples, validation & versioning policy |
| **2** | Ingestion & normalization | Loaders, canonical `JiraTicket`, raw payload retention, batch runner, logs |
| **3** | Change detection | `Snapshot` compare, `ChangeRecord`, fingerprints, downstream actions |
| **4** | Requirement → value stream classifier | Profiles, rules, embedding candidates, optional LLM adjudication |
| **5** | Ticket → value stream association | Metadata path + inferred path, scored decisions, audit |
| **6** | Incremental reprocessing | Impact closure over changed tickets; selective re-embed/re-map |
| **7** | Retrieval & evidence | Query APIs, `EvidencePacket`, analyst markdown |
| **8** | Hooks, skills, memory | Project skills under `.cursor/skills/` or `skills/`; optional Cursor hooks; persisted state only where justified |
| **9** | Testing & ops | Unit/integration tests, fixtures, CLI polish, architecture doc, decision log |

**Ordering rationale:** Contracts (Phase 1) before ingest (Phase 2); ingest before diff (Phase 3); diff before incremental logic (Phase 6); classifier (4–5) can parallelize documentation with 3 but should consume stable ticket/requirement shapes from Phase 1–2.

---

## 7. Proposed folder structure

```text
jira-ticket-process/
  pyproject.toml                 # deps: pydantic, typer, rich, orjson, etc.
  README.md                      # quickstart (Phase 9+)
  config/
    default.yaml                 # paths, embedding model id, thresholds
    value_streams/               # structured profiles (Phase 4)
      *.yaml
  src/
    jira_pipeline/               # import package (name TBD)
      __init__.py
      cli/                       # Typer apps: ingest, diff, classify, report
      contracts/                 # Pydantic models + schema export
      schemas/                   # generated *.json if not inline export
      ingest/
      normalize/
      snapshots/
      change_detection/
      classify/
      associate/
      incremental/
      retrieval/
      evidence/
      persistence/               # manifests, sqlite, artifact writers
      logging_config.py
  skills/                        # optional: project-specific Agent Skills (Phase 8)
    jira-pipeline-operate/
      SKILL.md
  hooks/                         # optional: Cursor hooks (validate artifacts)
    hooks.json
    *.sh
  tests/
    unit/
    integration/
    fixtures/
      jira_export_minimal.json
      jira_export_minimal.xml
  artifacts/                     # gitignored default output root
    runs/<run_id>/
  docs/
    architecture.md
    incremental-processing.md
    runbooks/
    decisions/
      0001-agent-skills-reuse.md
    phase-0-design.md            # this file
```

**Note:** Exact package name can be finalized in Phase 1; structure prioritizes **testable modules** and **clear boundaries** between deterministic and optional-LLM stages.

---

## 8. Proposed schemas and contracts (preview for Phase 1)

All entities carry **`schema_version`** (semver) and **`record_id`** / UUIDs where appropriate. Export **JSON Schema** from Pydantic for analyst tooling.

| Entity | Role | Key fields (non-exhaustive) |
|--------|------|-----------------------------|
| **JiraTicket** | Canonical normalized ticket | `ticket_key`, `project`, `issue_type`, `status`, `summary`, `description_text`, `components`, `labels`, `fix_versions`, `links`, `custom_fields` (namespaced), `raw_source_ref`, `normalized_at`, `content_hash`, `metadata_hash`, `relationship_hash` |
| **Requirement** | Logical requirement extracted from tickets or external catalog | `requirement_id`, `title`, `body`, `source_refs[]`, `value_stream_ids` (provisional), `embedding_ref` (optional) |
| **ValueStream** | Structured profile | `id`, `name`, `mission`, `keywords`, `anti_keywords`, `owners`, `source_system_refs` |
| **Snapshot** | Weekly (or batch) materialization | `snapshot_id`, `captured_at`, `source_export_path`, `ticket_index` (key → content/metadata/rel hashes), `stats` |
| **ChangeRecord** | Per-ticket or per-requirement delta | `change_id`, `snapshot_from`, `snapshot_to`, `ticket_key`, `change_types[]`, `before_hashes`, `after_hashes`, `payload_diff_summary`, `recommended_actions[]` |
| **MappingDecision** | Audit-friendly mapping | `decision_id`, `subject_type` (ticket/requirement), `subject_id`, `primary_value_stream_id`, `secondary_value_stream_ids`, `confidence`, `rationale`, `method` (metadata_rule, keyword, embedding, llm), `review_required`, `provenance[]` |
| **ProcessingState** | Run + cursor for incremental work | `last_successful_snapshot_id`, `pending_change_ids`, `embedding_model_version`, `index_revision`, `run_history[]` |
| **EvidencePacket** | Analyst-facing bundle | `packet_id`, `requirement_id`, `value_stream_scope`, `candidate_tickets[]` (scores, excerpts), `freshness` (snapshot ids, timestamps), `lineage` (export paths, hashes), `markdown_render_ref` |

**Validation strategy (Phase 1):** Pydantic validators for types and invariants; CI step to emit JSON Schema and verify samples; optional `check-jsonschema` on fixture outputs.

**Versioning strategy:** Bump `schema_version` on breaking changes; support **N-1 read** during transition via migration functions documented in ADR.

---

## 9. Rationale for implementation choices (Phase 0)

1. **Python + Pydantic:** Matches guardrails (typed, testable, analyst-inspectable JSON) and integrates cleanly with optional LLM calls later.
2. **Selective reuse of `rgconsulting12/agent-skills`:** Markdown skills for **process**; **`runtime/`** for optional **operational** patterns (typed run state, JSON Schema validation, JSONL traces, deterministic stepping)—**not** Jira ETL.
3. **Deterministic core:** Aligns with `docs/runtime-contract.md`’s emphasis on **deterministic scheduling** and explicit state, adapted to **domain batch steps** rather than generic plan/delegation tasks.
4. **Optional LLM only for adjudication:** Keeps cost and nondeterminism bounded; rules + embeddings produce candidates; LLM resolves borderline cases with explicit `MappingDecision` records.
5. **Hashes for semantic / metadata / relationships:** Enables precise incremental recomputation and clear `ChangeRecord` semantics.
6. **Artifacts as state:** Files under versioned `artifacts/runs/` plus a small manifest DB support lineage without hiding state in agent session caches.

---

## 10. Tests (Phase 0)

- **None.** Phase 0 is documentation-only.

---

## 11. Open issues and assumptions

1. **Fork drift:** `rgconsulting12/agent-skills` may track upstream changes; re-verify `runtime/` and schemas when pinning a version or submodule. README marketplace lines may still reference another GitHub org.
2. **Jira export shape:** Assumes XML export and/or JSON; exact field mappings depend on sample exports (to be added in fixtures Phase 9).
3. **Value stream source of truth:** Assumes configurable profiles in-repo; later integration with enterprise architecture tools is out of scope unless added later.
4. **Storage backend:** Default proposal is **SQLite + JSON artifacts**; may scale to Postgres/object storage without changing contracts.
5. **Embedding provider:** Not fixed in Phase 0; must be recorded in `ProcessingState` for reproducibility.
6. **Git initialization:** Repository is not yet under git; adopt standard branching/review when the team is ready (`git-workflow-and-versioning` skill applies at that time).

---

## 12. Phase 0 deliverables checklist

| Deliverable | Location / note |
|-------------|-----------------|
| Repo inventory | Section 2 |
| Reusable components from `rgconsulting12/agent-skills` | Sections 3–4, Appendix B |
| Gap analysis | Section 5 |
| Implementation plan | Section 6 |
| Proposed folder structure | Section 7 |
| Proposed schemas and contracts | Section 8 |
| Decision log (seed) | `docs/decisions/0001-agent-skills-reuse.md` (expand in Phase 8 if hook/skill choices change) |

---

## Appendix A — Files added in Phase 0

| File | Purpose |
|------|---------|
| `docs/phase-0-design.md` | Phase 0 consolidated design artifact |
| `docs/decisions/0001-agent-skills-reuse.md` | ADR: what we reuse from `agent-skills` vs own |

No application code, dependencies, or tests were added in Phase 0 per scope.

---

## Appendix B — Verified inventory snapshot (`rgconsulting12/agent-skills`)

**Revision reviewed:** `7143797` (short SHA from shallow clone, 2026-04-21).

**Top-level:**

- `skills/` — 20 skill directories (`SKILL.md` each); `idea-refine/` includes `scripts/idea-refine.sh`.
- `runtime/` — Python package: `cli.py`, `models.py`, `adapters/`, `delegation/`, `observability/`, `orchestrator/`, `planner/`, `policy/`, `workspace/`, `schemas/*.schema.json`, `examples/sample-plan*.json`.
- `tests/runtime_phase1/`, `tests/runtime_phase2a/`, `tests/runtime_phase2b/` — `unittest` suites.
- `agents/` — `code-reviewer.md`, `security-auditor.md`, `test-engineer.md`.
- `hooks/` — `hooks.json`, `session-start.sh`, `simplify-ignore.sh`, `simplify-ignore-test.sh`, `SIMPLIFY-IGNORE.md`.
- `references/` — `accessibility-checklist.md`, `performance-checklist.md`, `security-checklist.md`, `testing-patterns.md` (no `orchestration-patterns.md` in this tree).
- `docs/` — includes `runtime-contract.md`, `skill-anatomy.md`, IDE setup guides.
- `.claude/commands/` — seven lifecycle commands (`spec`, `plan`, `build`, etc.).

**Pinning:** When this project vendors or submodules `agent-skills`, record full `git rev-parse HEAD` and date in `docs/decisions/` or `pyproject.toml` extras notes.
