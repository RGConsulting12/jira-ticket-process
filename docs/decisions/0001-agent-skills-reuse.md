# ADR 0001 — Reuse of `agent-skills` (rgconsulting12/agent-skills)

**Status:** Accepted (Phase 0)  
**Date:** 2026-04-21  
**Updated:** 2026-04-21 — canonical repo [rgconsulting12/agent-skills](https://github.com/rgconsulting12/agent-skills); clone verified from automation environment.

## Context

The Jira requirement pipeline needs modular skills, hooks, and state patterns where appropriate. The **authoritative** reference repository is **[rgconsulting12/agent-skills](https://github.com/rgconsulting12/agent-skills)**—a public fork that adds a Python **`runtime/`** (plan execution, delegation, JSON Schemas, JSONL traces) on top of the markdown skill library.

A shallow clone **succeeded** here; inventory: [docs/phase-0-design.md §3, §4, Appendix B](../phase-0-design.md).

## Decision

1. **Reuse (process):** Adopt selected **`SKILL.md` workflows**, **`agents/`** personas for code review, and optional **`hooks/`** for developer/agent ergonomics when maintaining *this* repo.
2. **Reuse (patterns, optional):** Treat **`runtime/`** as a source of **patterns or optional adjunct** (typed run state, schema validation, append-only JSONL logs, deterministic stepping)—**not** as the Jira domain layer. Prefer **clear Pydantic models** here; only integrate `runtime` as a library or submodule if an explicit human-in-the-loop or plan-driven ops workflow justifies it (Phase 8+).
3. **Do not conflate schemas:** `runtime/schemas/*` describe **plans and runs**, not **`JiraTicket`** / **`Requirement`**. Domain schemas remain **owned by this repository** (Phase 1).
4. **Hooks:** Hooks in `rgconsulting12/agent-skills` are **not** the production Jira ingestion path.

## Consequences

- Jira ETL, classification, and evidence generation are implemented **here** with deterministic defaults.
- If the team pins `agent-skills`, record **commit SHA** and review **fork drift** when upgrading (see Phase 0 open issues).

## Review

Revisit when Phase 8 (hooks/skills/memory) and any **runtime integration** decision are implemented.
