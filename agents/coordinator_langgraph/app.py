"""Coordinator HTTP API (runs on Azure Container Apps).

GET  /                   small chat UI for trying requests interactively
POST /trip               {"request": "..."}
POST /trip?trace=true    also returns the step-by-step trace
POST /trip/stream        same, streamed as NDJSON: one line per trace step, then the result
GET  /healthz
"""

import asyncio
import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Query
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

load_dotenv()


def _configure_telemetry() -> None:
    # Application Insights in Azure only.
    if not os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING"):
        return
    os.environ.setdefault("OTEL_SERVICE_NAME", "travel-coordinator")
    from azure.monitor.opentelemetry import configure_azure_monitor
    from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor

    configure_azure_monitor()
    HTTPXClientInstrumentor().instrument()  # A2A calls go through httpx


_configure_telemetry()

from agents.coordinator_langgraph import trace  # noqa: E402
from agents.coordinator_langgraph.graph import build_graph, warm_up  # noqa: E402
from agents.coordinator_langgraph.main import DEFAULT_REQUEST  # noqa: E402


class TripIn(BaseModel):
    request: str = DEFAULT_REQUEST


class TripOut(BaseModel):
    policy_decision: str | None
    policy_response: str | None
    booking_response: str | None
    final_answer: str
    duration_ms: int
    trace: list[dict] | None = None


app = FastAPI(title="Contoso Travel Coordinator", version="2.0.0")
_graph = None
_warm_task: asyncio.Task | None = None


def graph():
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph


async def _warm() -> None:
    try:
        await asyncio.to_thread(graph)
        await warm_up()
        print("Warm-up done: graph built, tokens and Agent Cards cached.")
    except Exception as exc:  # warm-up is best effort; the first request retries everything
        print(f"Warm-up skipped: {type(exc).__name__}: {exc}")


@app.on_event("startup")
async def _start_warm_up() -> None:
    global _warm_task
    _warm_task = asyncio.create_task(_warm())


@app.get("/", include_in_schema=False)
async def ui() -> FileResponse:
    return FileResponse(Path(__file__).with_name("ui.html"))


@app.get("/healthz")
async def healthz() -> dict:
    return {"status": "ok", "revision": os.getenv("CONTAINER_APP_REVISION", "local")}


@app.post("/trip", response_model=TripOut)
async def plan_trip(body: TripIn, include_trace: bool = Query(False, alias="trace")) -> TripOut:
    started = time.perf_counter()
    events = trace.start()
    trace.event("user", "coordinator", "request", "POST /trip", body.request)

    result = await graph().ainvoke({"user_request": body.request})
    return _trip_out(result, started, events if include_trace else None)


@app.post("/trip/stream")
async def plan_trip_stream(body: TripIn) -> StreamingResponse:
    async def lines():
        started = time.perf_counter()
        events = trace.start()
        trace.event("user", "coordinator", "request", "POST /trip", body.request)
        # The task copies this context, so it appends to the same `events` list.
        run = asyncio.create_task(graph().ainvoke({"user_request": body.request}))
        sent = 0
        while True:
            finished = run.done()
            while sent < len(events):
                yield json.dumps({"type": "event", **events[sent]}, default=str) + "\n"
                sent += 1
            if finished:
                break
            await asyncio.wait({run}, timeout=0.25)
        try:
            result = run.result()
        except Exception as exc:  # surface the failure to the UI instead of dropping the stream
            yield json.dumps({"type": "error", "message": f"{type(exc).__name__}: {exc}"}) + "\n"
            return
        out = _trip_out(result, started, events)
        yield json.dumps({"type": "result", **out.model_dump()}, default=str) + "\n"

    return StreamingResponse(
        lines(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def _trip_out(result: dict, started: float, events: list[dict] | None) -> TripOut:
    trace.event("coordinator", "user", "response", "Final answer", result["final_answer"])
    return TripOut(
        policy_decision=result.get("policy_decision"),
        policy_response=result.get("policy_response"),
        booking_response=result.get("booking_response"),
        final_answer=result["final_answer"],
        duration_ms=round((time.perf_counter() - started) * 1000),
        trace=events,
    )
