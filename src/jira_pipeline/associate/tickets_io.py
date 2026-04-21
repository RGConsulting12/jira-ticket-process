"""Load normalized JiraTicket JSON files."""

from __future__ import annotations

import json
from pathlib import Path

from jira_pipeline.contracts.jira_ticket import JiraTicket


class TicketsLoadError(ValueError):
    pass


def load_tickets_from_dir(directory: Path) -> list[JiraTicket]:
    d = directory.resolve()
    if not d.is_dir():
        raise TicketsLoadError(f"Not a directory: {d}")
    tickets: list[JiraTicket] = []
    for path in sorted(d.glob("*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise TicketsLoadError(f"{path}: expected object")
        tickets.append(JiraTicket.model_validate(raw))
    return tickets
