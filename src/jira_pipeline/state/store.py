"""Load/save per-ticket state and global ProcessingState as JSON."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jira_pipeline.contracts.processing_state import ProcessingState
from jira_pipeline.contracts.ticket_processing_state import TicketProcessingState

GLOBAL_STATE_FILENAME = "global_processing_state.json"
TICKETS_SUBDIR = "tickets"


def _json_default(o: Any) -> Any:
    if hasattr(o, "isoformat"):
        return o.isoformat()
    raise TypeError(type(o))


def load_ticket_states(state_root: Path) -> dict[str, TicketProcessingState]:
    d = state_root / TICKETS_SUBDIR
    if not d.is_dir():
        return {}
    out: dict[str, TicketProcessingState] = {}
    for path in sorted(d.glob("*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        st = TicketProcessingState.model_validate(raw)
        out[st.ticket_key] = st
    return out


def save_ticket_states(state_root: Path, states: dict[str, TicketProcessingState]) -> None:
    d = state_root / TICKETS_SUBDIR
    d.mkdir(parents=True, exist_ok=True)
    for key, st in sorted(states.items()):
        path = d / f"{key.replace('/', '_')}.json"
        path.write_text(
            json.dumps(st.model_dump(mode="json"), indent=2, default=_json_default) + "\n",
            encoding="utf-8",
        )


def load_global_processing_state(state_root: Path) -> ProcessingState | None:
    path = state_root / GLOBAL_STATE_FILENAME
    if not path.is_file():
        return None
    return ProcessingState.model_validate(json.loads(path.read_text(encoding="utf-8")))


def save_global_processing_state(state_root: Path, state: ProcessingState) -> None:
    state_root.mkdir(parents=True, exist_ok=True)
    path = state_root / GLOBAL_STATE_FILENAME
    path.write_text(
        json.dumps(state.model_dump(mode="json"), indent=2, default=_json_default) + "\n",
        encoding="utf-8",
    )
