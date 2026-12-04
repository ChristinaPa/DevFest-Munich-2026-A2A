---
title: Tracing across all three agents with OpenTelemetry
description: How to get one end-to-end trace across the LangGraph coordinator on Azure, the Microsoft Foundry policy agent, and the Google ADK booking agent on Vertex AI Agent Engine
ms.date: 2026-12-03
ms.topic: how-to
keywords:
  - opentelemetry
  - tracing
  - a2a
  - application insights
  - cloud trace
estimated_reading_time: 10
---

## The short answer

Every hop in this demo is HTTP, and every platform speaks [OpenTelemetry](https://opentelemetry.io/docs/). The coordinator starts a trace, and its HTTP client puts a W3C `traceparent` header on each [A2A](https://a2a-protocol.org) call. Each agent then traces its own work with the OpenTelemetry GenAI conventions (`invoke_agent`, `chat`, `execute_tool`):

* Coordinator ([LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) on [Azure Container Apps](https://learn.microsoft.com/azure/container-apps/overview)): [Application Insights](https://learn.microsoft.com/azure/azure-monitor/app/app-insights-overview)
* Policy agent ([Microsoft Foundry](https://learn.microsoft.com/azure/ai-foundry/agents/overview)): Application Insights, built in, no code
* Booking agent ([Google ADK](https://google.github.io/adk-docs/) on [Agent Engine](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/agent-engine/overview)): [Cloud Trace](https://docs.cloud.google.com/trace/docs/overview), built in, one setting

You correlate the pieces by trace ID, and the A2A task ID is a fallback that always works. If you want one screen for everything, the booking agent can also export its spans to Application Insights.

> [!NOTE]
> The demo itself does not use OpenTelemetry for the step-by-step view. `agents/coordinator_langgraph/trace.py` records a teaching trace that the replay page and the chat UI show. The OpenTelemetry setup below sits next to it and changes nothing in the demo.

## What is in this folder

| File                   | Purpose                                                                                                                                                    |
|------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `tracing.py`           | Coordinator setup: exporter, `traceparent` on A2A calls, LangGraph spans                                                                                   |
| `booking_tracing.py`   | Agent Engine telemetry settings, optional export to Application Insights                                                                                   |
| `trace_one_request.py` | Runs one request locally and prints the span tree, nothing leaves your machine                                                                             |
| `queries.kql`          | Application Insights [queries](https://learn.microsoft.com/azure/azure-monitor/logs/log-query-overview): slowest trips, one trip end to end, p95 per agent |
| `requirements.txt`     | Optional packages for the above                                                                                                                            |

## How one trace crosses three runtimes

```mermaid
sequenceDiagram
    autonumber
    participant U as Employee
    participant C as Coordinator<br/>(Container Apps)
    participant P as Policy agent<br/>(Foundry)
    participant B as Booking agent<br/>(Agent Engine)
    U->>C: POST /trip (root span, trace id T)
    C->>C: invoke_agent extract_trip, chat gpt-4.1-mini
    C->>P: A2A SendMessage + traceparent: 00-T-...
    Note over P: Foundry server-side spans<br/>(Application Insights)
    P-->>C: Task + Artifact (task id recorded on span)
    C->>B: A2A SendMessage + traceparent: 00-T-...
    Note over B: ADK spans: invoke_agent,<br/>call_llm, execute_tool (Cloud Trace)
    B-->>C: Task + Artifact (task id recorded on span)
    C->>C: invoke_agent compose_answer, chat gpt-4.1-mini
```

Two keys tie the pieces together:

* The trace ID travels in the `traceparent` header. A platform that continues incoming W3C context puts its spans in the same trace.
* The A2A task ID comes back in every response. The coordinator records it as `a2a.task_id` on its span, so you can always find the matching task on the remote side, even if that platform starts a new trace.

> [!IMPORTANT]
> Whether Foundry and Agent Engine *continue* an incoming `traceparent` is up to each platform. Check it once with [Verify that the trace crosses clouds](#verify-that-the-trace-crosses-clouds). Correlating by task ID works either way.

## Try it locally first

```bash
pip install -r observability/requirements.txt
python -m observability.trace_one_request "I'm Mia from Berlin, speaking in Munich 2026-12-14 to 2026-12-16, budget EUR 900."
```

Output from a real run (without the optional packages, so no HTTP or per-node spans):

```text
trace id: 5315457159b37c63c9cccef9afd094a4
  -> policy: traceparent 00-5315457159b37c63c9cccef9afd094a4-b1c68cd8f44b7c91-01
  -> booking: traceparent 00-5315457159b37c63c9cccef9afd094a4-2f1521ea87d24bef-01

POST /trip (local)  [57,405 ms]
  invoke_agent travel-policy-agent  [9,932 ms]  {'a2a.peer': 'policy', 'a2a.task_id': 'resp_08f9...'}
    a2a.client.transports.jsonrpc.JsonRpcTransport.send_message  [9,041 ms]
  invoke_agent Contoso Booking Agent  [17,164 ms]  {'a2a.peer': 'booking', 'a2a.task_id': '868bd07f-...'}
    a2a.client.transports.rest.RestTransport.send_message  [16,397 ms]
```

The `a2a.client.transports.*` spans come from the A2A Python SDK itself: it is already instrumented and emits spans as soon as an OpenTelemetry provider exists. With the optional packages installed you also get one span per LangGraph node, one `chat` span per LLM call, and one HTTP span per request.

## Step 1: Coordinator (Azure Container Apps)

The coordinator already exports to Application Insights: `infra/coordinator.bicep` creates the resource and sets `APPLICATIONINSIGHTS_CONNECTION_STRING`, and `app.py` calls `configure_azure_monitor()` and instruments httpx. That gives you the request span and the raw HTTP calls. Three additions make it agent-aware.

1. Copy `observability/tracing.py` to `agents/coordinator_langgraph/tracing.py` (the container image only includes that folder).

2. In `app.py`, replace `_configure_telemetry()` with:

   ```python
   from agents.coordinator_langgraph.tracing import configure_tracing

   if os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING"):
       configure_tracing()
   ```

3. In `a2a_client.py`, wrap the body of `ask()` in a span and record the task ID:

   ```python
   from agents.coordinator_langgraph.tracing import a2a_span, record_a2a_task

   async def ask(card, text, auth, peer="remote"):
       with a2a_span(peer, card.name, _binding(card)):
           ...  # existing body
           # where the task arrives (event.HasField("task")):
           record_a2a_task(task.id, task.context_id, TaskState.Name(task.status.state))
   ```

4. Add `langchain-azure-ai[opentelemetry]` to `agents/coordinator_langgraph/requirements.txt` for per-node LangGraph and `chat` spans, then run `azd deploy`.

Prompts and answers are not recorded by default. Set `TRACE_CAPTURE_CONTENT=true` only where you have consent to store them.

## Step 2: Policy agent (Microsoft Foundry)

No code. Foundry records server-side traces for Prompt agents once the project has an Application Insights resource.

1. In the Foundry portal, open the project and select **Build** > **Agents** > **Traces**.
2. Select **Connect** and choose the Application Insights resource the coordinator uses (the `appi-...` resource in the resource group `azd up` created). Using the same resource puts both Azure agents in one place.
3. Send a trip request, then refresh **Traces**. Each policy check shows the model call and the [File Search](https://learn.microsoft.com/azure/ai-foundry/agents/how-to/tools/file-search) tool call.

You need the **Log Analytics Reader** role on the Application Insights resource to query the traces.

## Step 3: Booking agent (Vertex AI Agent Engine)

Agent Engine has built-in ADK tracing to Cloud Trace. Turn it on with environment variables at deploy time.

1. Enable the Telemetry API, Cloud Trace API, and Cloud Logging API in the Google Cloud project.
2. In `agents/booking_adk/deploy_agent_engine.py`, add the variables from `booking_tracing.AGENT_ENGINE_TELEMETRY_ENV` to `env_vars`:

   ```python
   "env_vars": {
       "GOOGLE_GENAI_USE_VERTEXAI": "TRUE",
       "GEMINI_MODEL": os.environ.get("GEMINI_MODEL", "gemini-3.5-flash"),
       "GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY": "true",
       "OTEL_SEMCONV_STABILITY_OPT_IN": "gen_ai_latest_experimental",
       "OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT": "NO_CONTENT",
   },
   ```

3. Redeploy with `gcloud builds submit --config agents/booking_adk/cloudbuild.yaml --region europe-west4 .`
4. In the Google Cloud console, open **Agent Platform** > **Deployments** > *Contoso Booking Agent* > **Traces**. Each request shows `invoke_agent booking_agent`, the Gemini calls, and one `execute_tool` span per `search_flights` and `search_hotels` call.

## Step 4 (optional): One place for everything

Pick one of these if you want all three agents in a single view.

### Option A: Send the booking agent's spans to Application Insights as well

`booking_tracing.add_azure_monitor_export()` adds an Application Insights exporter next to Agent Engine's Cloud Trace exporter, so spans go to both.

1. Copy `observability/booking_tracing.py` into `agents/booking_adk/` (Agent Engine only ships that folder).
2. Call `add_azure_monitor_export()` at the top of `BookingAgentExecutor._init_runner` in `a2a_agent.py`.
3. Add `azure-monitor-opentelemetry-exporter` to `REQUIREMENTS` in `deploy_agent_engine.py`.
4. Store the Application Insights connection string in Secret Manager and pass it to the deployment as `APPLICATIONINSIGHTS_CONNECTION_STRING`.

### Option B: An OpenTelemetry Collector in the middle

Point every agent at a Collector with `OTEL_EXPORTER_OTLP_ENDPOINT` (the coordinator's `configure_tracing()` already picks this up) and let the Collector fan out to Azure Monitor, Google Cloud, or any other backend such as Jaeger, Grafana Tempo, or Datadog. Choose this when you already run a Collector, or when the backend may change.

## Verify that the trace crosses clouds

1. Run one request and copy the trace ID (`operation_Id` in Application Insights, query 1 in `queries.kql`, or the `trace id` line from `trace_one_request.py`).
2. Foundry: run query 2 in `queries.kql` with that ID. If Foundry's spans appear in the result, it continued the trace. If not, look up the trip's `a2a.task_id` in the Foundry **Traces** view instead.
3. Agent Engine: in Cloud Trace, search for the same 32-character trace ID. If the booking agent's `invoke_agent` span appears there, Agent Engine continued the trace. If not, filter by time and match the `a2a.task_id`.

## Questions people ask

**Can I see one trace across Azure and Google?**
Yes. The trace ID crosses on the `traceparent` header. Whether each managed platform continues it is the thing to verify once; if one doesn't, you correlate by A2A task ID, which is on every span the coordinator records. For a single view, use Step 4.

**Does A2A define tracing?**
No. A2A is [JSON-RPC](https://www.jsonrpc.org/specification) or HTTP+JSON over HTTP, so standard W3C Trace Context headers work unchanged. The A2A Python SDK ships OpenTelemetry instrumentation for its client and server classes.

**Why not just use the demo's own trace?**
`trace.py` is a teaching aid for one request inside the coordinator. OpenTelemetry gives you every request, the remote agents' internals, durations as metrics, and alerting.

**Do prompts and answers end up in the traces?**
Not with these settings. Content capture is off on all three: `TRACE_CAPTURE_CONTENT` on the coordinator, `NO_CONTENT` on Agent Engine. For Foundry, check the content recording setting on the project.

**Where did the time go in a slow request?**
Query 3 in `queries.kql` shows p50 and p95 per agent and per LLM call. In our runs most of the time is the two remote agents (about 10 and 15 seconds), not the coordinator.

**What does it cost?**
Application Insights bills by ingested data, and Cloud Trace has a free tier and then bills by spans ingested. Without prompt content, a trip produces a few dozen small spans.

**Do I need a vendor SDK?**
Only to export. Spans are created with the OpenTelemetry API; the Azure Monitor or Google exporter is configuration.

## References

* [Set up tracing for AI agents in Microsoft Foundry](https://learn.microsoft.com/azure/foundry/observability/how-to/trace-agent-setup)
* [Agent tracing overview in Microsoft Foundry](https://learn.microsoft.com/azure/foundry/observability/concepts/trace-agent-concept)
* [Trace LangChain and LangGraph apps with Foundry and Azure Monitor](https://learn.microsoft.com/azure/foundry/how-to/develop/langchain-traces)
* [Set up tracing for Agent Engine (Agent Runtime)](https://docs.cloud.google.com/gemini-enterprise-agent-platform/scale/runtime/tracing)
* [Instrument ADK applications with OpenTelemetry](https://docs.cloud.google.com/stackdriver/docs/instrumentation/ai-agent-adk)
* [ADK traces](https://adk.dev/observability/traces/)
* [OpenTelemetry GenAI semantic conventions](https://opentelemetry.io/docs/specs/semconv/gen-ai/)
* [W3C Trace Context](https://www.w3.org/TR/trace-context/)
