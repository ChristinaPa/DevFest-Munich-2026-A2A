"""Trace one coordinator request locally and print the OpenTelemetry span tree.

    python -m observability.trace_one_request ["your own trip request"]

Uses an in-memory exporter, so nothing leaves your machine. Needs the same
setup as the coordinator (az login, gcloud ADC, a filled-in .env). Install
observability/requirements.txt for HTTP and per-node LangGraph spans; without
it you still get the request and A2A spans.

The demo code isn't modified: this script wraps the coordinator's `ask()` at
runtime to add one `invoke_agent <agent>` span per A2A call.
"""

from __future__ import annotations

import asyncio
import sys

from dotenv import load_dotenv
from opentelemetry import trace
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

load_dotenv()
sys.stdout.reconfigure(encoding="utf-8")

from agents.coordinator_langgraph import graph as graph_module  # noqa: E402
from agents.coordinator_langgraph import trace as demo_trace  # noqa: E402
from agents.coordinator_langgraph.main import DEFAULT_REQUEST  # noqa: E402
from observability.tracing import a2a_span, configure_tracing, record_a2a_task  # noqa: E402


def _wrap_ask(events: list[dict]) -> None:
    original_ask = graph_module.ask

    async def traced_ask(card, text, auth, peer="remote"):
        bindings = ",".join(str(i.protocol_binding) for i in card.supported_interfaces)
        with a2a_span(peer, card.name, bindings) as span:
            ctx = span.get_span_context()
            print(f"  -> {peer}: traceparent 00-{ctx.trace_id:032x}-{ctx.span_id:016x}-01")
            seen = len(events)
            answer = await original_ask(card, text, auth, peer=peer)
            for event in events[seen:]:
                detail = event.get("detail")
                if isinstance(detail, dict) and "task_id" in detail:
                    record_a2a_task(detail["task_id"], detail.get("context_id", ""), event["title"])
            return answer

    graph_module.ask = traced_ask


def _print_tree(spans) -> None:
    children: dict[int | None, list] = {}
    for s in spans:
        children.setdefault(s.parent.span_id if s.parent else None, []).append(s)
    keys = ("a2a.peer", "a2a.task_id", "gen_ai.agent.name", "http.url", "url.full", "http.status_code")

    def walk(parent_id, depth):
        for s in sorted(children.get(parent_id, []), key=lambda x: x.start_time):
            ms = (s.end_time - s.start_time) / 1e6
            attrs = {k: s.attributes[k] for k in keys if k in s.attributes}
            print(f"{'  ' * depth}{s.name}  [{ms:,.0f} ms]  {attrs if attrs else ''}")
            walk(s.context.span_id, depth + 1)

    walk(None, 0)


async def main() -> None:
    request = " ".join(sys.argv[1:]) or DEFAULT_REQUEST
    exporter = InMemorySpanExporter()
    print(f"exporter: {configure_tracing(span_exporter=exporter)}")

    events = demo_trace.start()
    _wrap_ask(events)
    tracer = trace.get_tracer("trace_one_request")
    with tracer.start_as_current_span("POST /trip (local)") as root:
        print(f"trace id: {root.get_span_context().trace_id:032x}")
        result = await graph_module.build_graph().ainvoke({"user_request": request})

    print("\n" + "=" * 70 + "\nSpan tree (one trace, all agents the coordinator called)\n" + "=" * 70)
    _print_tree(exporter.get_finished_spans())
    print(f"\npolicy decision: {result.get('policy_decision')}")


if __name__ == "__main__":
    asyncio.run(main())
