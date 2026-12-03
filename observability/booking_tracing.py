"""OpenTelemetry for the Booking agent (Google ADK on Vertex AI Agent Engine).

Two pieces:

* `AGENT_ENGINE_TELEMETRY_ENV`: environment variables that turn on Agent
  Engine's built-in ADK tracing to Cloud Trace. Merge them into `env_vars` in
  agents/booking_adk/deploy_agent_engine.py and redeploy.
* `add_azure_monitor_export()`: optional. Also sends the booking agent's spans
  to Application Insights, so all three agents show up in one place. Call it
  once inside the Agent Engine container, for example at the top of
  `BookingAgentExecutor._init_runner` in agents/booking_adk/a2a_agent.py.

Opt-in: nothing in the demo imports this module. Agent Engine only ships
agents/booking_adk, so copy this file there if you use the second piece.
"""

from __future__ import annotations

import os

AGENT_ENGINE_TELEMETRY_ENV = {
    # Traces, logs and metrics for the agent, without prompt or response text.
    "GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY": "true",
    # Latest OpenTelemetry GenAI semantic conventions (invoke_agent, execute_tool, ...).
    "OTEL_SEMCONV_STABILITY_OPT_IN": "gen_ai_latest_experimental",
    # Prompt and response capture. Keep "NO_CONTENT" unless you have consent to log it.
    "OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT": "NO_CONTENT",
}


def add_azure_monitor_export() -> bool:
    """Add an Application Insights exporter next to Agent Engine's Cloud Trace exporter.

    Needs `azure-monitor-opentelemetry-exporter` in the deployment requirements and
    APPLICATIONINSIGHTS_CONNECTION_STRING in the environment (store it in Secret
    Manager rather than as a plain environment variable).
    """
    connection_string = os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING")
    if not connection_string:
        return False

    from azure.monitor.opentelemetry.exporter import AzureMonitorTraceExporter
    from opentelemetry import trace
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    provider = trace.get_tracer_provider()
    if not hasattr(provider, "add_span_processor"):
        # No SDK provider yet (telemetry disabled): nothing to attach to.
        return False
    provider.add_span_processor(BatchSpanProcessor(AzureMonitorTraceExporter(connection_string=connection_string)))
    return True
