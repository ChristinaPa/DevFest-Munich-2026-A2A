"""Step-by-step trace of one request, returned by POST /trip?trace=true."""

import time
from contextvars import ContextVar
from typing import Any

_events: ContextVar[list[dict] | None] = ContextVar("trace_events", default=None)
_start: ContextVar[float] = ContextVar("trace_start", default=0.0)

MAX_DETAIL_CHARS = 6000


def start() -> list[dict]:
    events: list[dict] = []
    _events.set(events)
    _start.set(time.perf_counter())
    return events


def event(source: str, target: str | None, kind: str, title: str, detail: Any = None) -> None:
    """Record one step. `source`/`target` are lanes: user, coordinator, policy, booking."""
    events = _events.get()
    if events is None:
        return
    if isinstance(detail, str) and len(detail) > MAX_DETAIL_CHARS:
        detail = detail[:MAX_DETAIL_CHARS] + "\n... (truncated)"
    events.append({
        "t_ms": round((time.perf_counter() - _start.get()) * 1000),
        "from": source,
        "to": target,
        "kind": kind,
        "title": title,
        "detail": detail,
    })
