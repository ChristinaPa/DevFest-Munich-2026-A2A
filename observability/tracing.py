"""OpenTelemetry for the coordinator (LangGraph on Azure Container Apps).

`configure_tracing()` does three things:

1. Picks an exporter: Application Insights, any OTLP collector, or the console.
2. Instruments httpx, so every A2A call carries a W3C `traceparent` header.
3. Emits GenAI spans (`invoke_agent`, `chat`) for each LangGraph node and LLM
   call through langchain-azure-ai, when that package is installed.

`a2a_span()` wraps one A2A call in an `invoke_agent <agent>` CLIENT span and
records the A2A task and context IDs, the keys you can always use to correlate
with the remote agent's own traces.

Opt-in: nothing in the demo imports this module. See observability/README.md.
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Iterator

from opentelemetry import trace
from opentelemetry.trace import Span, SpanKind

SERVICE_NAME = "travel-coordinator"
_tracer = trace.get_tracer(SERVICE_NAME)
_configured = False


def _content_recording() -> bool:
    # Prompts and answers can contain personal data, so they're off unless you opt in.
    return os.getenv("TRACE_CAPTURE_CONTENT", "false").lower() == "true"


def configure_tracing(span_exporter=None) -> str:
    """Set up tracing once per process. Returns the exporter that was chosen.

    Order of preference: an explicit `span_exporter` (tests, local scripts),
    then APPLICATIONINSIGHTS_CONNECTION_STRING, then OTEL_EXPORTER_OTLP_ENDPOINT,
    then the console.
    """
    global _configured
    if _configured:
        return "already-configured"
    os.environ.setdefault("OTEL_SERVICE_NAME", SERVICE_NAME)

    if span_exporter is None and os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING"):
        from azure.monitor.opentelemetry import configure_azure_monitor

        configure_azure_monitor()  # also instruments FastAPI, so POST /trip becomes the root span
        chosen = "azure-monitor"
    else:
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import (
            BatchSpanProcessor,
            ConsoleSpanExporter,
            SimpleSpanProcessor,
        )

        provider = TracerProvider(resource=Resource.create({"service.name": SERVICE_NAME}))
        if span_exporter is not None:
            provider.add_span_processor(SimpleSpanProcessor(span_exporter))
            chosen = type(span_exporter).__name__
        elif os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
            from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

            provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
            chosen = "otlp"
        else:
            provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
            chosen = "console"
        trace.set_tracer_provider(provider)

    _instrument_httpx()
    _instrument_langgraph()
    _configured = True
    return chosen


def _instrument_httpx() -> None:
    try:
        from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
    except ImportError:
        print("tracing: opentelemetry-instrumentation-httpx missing, A2A calls won't carry traceparent")
        return
    HTTPXClientInstrumentor().instrument()


def _instrument_langgraph() -> None:
    try:
        from langchain_azure_ai.callbacks.tracers import enable_auto_tracing
    except ImportError:
        print("tracing: langchain-azure-ai missing, no per-node LangGraph spans")
        return
    enable_auto_tracing(
        agent_id=SERVICE_NAME,
        enable_content_recording=_content_recording(),
        trace_all_langgraph_nodes=True,
        auto_configure_azure_monitor=False,  # configure_tracing() already set the provider
    )


@contextmanager
def a2a_span(peer: str, agent_name: str, binding: str = "") -> Iterator[Span]:
    """CLIENT span around one A2A call, named with the GenAI convention `invoke_agent <name>`."""
    with _tracer.start_as_current_span(
        f"invoke_agent {agent_name}",
        kind=SpanKind.CLIENT,
        attributes={
            "gen_ai.operation.name": "invoke_agent",
            "gen_ai.agent.name": agent_name,
            "a2a.peer": peer,
            "a2a.protocol_binding": binding,
        },
    ) as span:
        yield span


def record_a2a_task(task_id: str, context_id: str = "", state: str = "") -> None:
    """Attach the A2A task identity to the current span (the correlation fallback)."""
    span = trace.get_current_span()
    span.set_attribute("a2a.task_id", task_id)
    if context_id:
        span.set_attribute("a2a.context_id", context_id)
    if state:
        span.set_attribute("a2a.task_state", state)
