import json
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

from ska.config import settings

_lock = Lock()


def audit_log(
    *,
    team: str,
    tool: str,
    query: str,
    outcome: str,
    detail: str | None = None,
) -> None:
    path = settings.ska_audit_log
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "team": team,
        "tool": tool,
        "query": query[:500],
        "outcome": outcome,
    }
    if detail:
        record["detail"] = detail[:200]
    line = json.dumps(record, ensure_ascii=False)
    with _lock:
        with path.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")