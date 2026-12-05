---
title: Ideas to make it enterprise-ready
description: Next steps that turn the A2A travel assistant demo into something closer to a production system, grouped by identity, data, protocol, observability, quality, and operations
---

## 🚀 From demo to enterprise

The demo keeps each agent simple so the [A2A protocol](https://a2a-protocol.org)
stays visible. These are ideas for taking it further. None of them are
implemented yet, except where a section says so. Pick the ones that match your
own scenario.

| Area                                                  | Today                                              | Next step                                                      |
|-------------------------------------------------------|----------------------------------------------------|----------------------------------------------------------------|
| [Identity](#-identity-act-on-behalf-of-the-user)      | Agents trust the coordinator's service identity    | Pass the signed-in user's identity to every agent              |
| [Data](#-data-real-sources-instead-of-sample-data)    | Booking agent uses hard-coded flights and hotels   | Read inventory from a governed data store or a live travel API |
| [Protocol](#-protocol-use-more-of-a2a)                | One round per call, text artifacts, polling        | Structured artifacts, multi-turn tasks, push notifications     |
| [Observability](#-observability-one-trace-across-clouds) | Tracing available but opt-in                    | Always-on tracing, dashboards, and alerts                      |
| [Quality and safety](#-quality-and-safety)            | Manual testing                                     | Automated evaluations, guardrails, and regression tests        |
| [Operations](#-operations)                            | Manual deployments                                 | CI/CD, private networking, resilience, and cost controls       |

## 🔐 Identity: act on behalf of the user

Today the employee signs in to the coordinator, but the coordinator calls both
agents with its own identity and sends the traveler's name as plain text. The
agents can't check who the request is really for.

* **On-behalf-of (OBO) for Foundry.** The coordinator exchanges the user's
  [Entra ID](https://learn.microsoft.com/entra/fundamentals/whatis) token for a
  token to call the policy agent as that user. The agent's tools then apply the
  user's own permissions, for example to look up the real job grade and manager
  in an HR system, or to return only the policy documents the user may read.
  See [on-behalf-of flow](https://learn.microsoft.com/entra/identity-platform/v2-oauth2-on-behalf-of-flow).
* **User identity across clouds.** [Google Workforce Identity Federation](https://docs.cloud.google.com/iam/docs/workforce-identity-federation)
  lets Google trust Entra ID for people, the way Workload Identity Federation
  already does for the coordinator. The booking agent could then read only the
  traveler's own profile, corporate card, or loyalty numbers.
* **`auth-required` tasks.** When an agent needs extra consent mid-task, it can
  return the A2A task state `auth-required`, and the caller supplies the
  credentials before the same task continues.

## 🗄️ Data: real sources instead of sample data

* **Booking inventory in BigQuery.** Move `FLIGHTS` and `HOTELS` out of
  `agents/booking_adk/agent.py` into [BigQuery](https://docs.cloud.google.com/bigquery/docs/introduction)
  tables owned by the travel desk. Keep the `search_flights` and
  `search_hotels` signatures, so Gemini sees the same tools, and query with
  fixed, parameterized SQL rather than letting the model write SQL. The agent
  reads with its own Google identity, so no keys are needed.
* **MCP in front of the data.** Expose the same searches through
  [MCP Toolbox for Databases](https://github.com/googleapis/mcp-toolbox). The
  booking agent becomes an MCP client, which shows both protocols in one system:
  MCP connects an agent to its tools, A2A connects agents to each other.
* **Live travel APIs.** Connect a provider such as [Duffel](https://duffel.com)
  for flights. Store its API key in Secret Manager, add timeouts and a fallback,
  and expect results to change between runs.
* **Policy updates without developers.** The policy agent already reads a PDF
  from Blob Storage through [Foundry IQ](https://learn.microsoft.com/azure/foundry/agents/how-to/foundry-iq-connect)
  (see [deployment](deployment.md#foundry-iq-variant-policy-pdf-in-blob-storage)).
  Next steps: an indexer schedule so new PDFs are picked up automatically,
  document-level permissions, and a review workflow for HR, for example policy
  changes by pull request.
* **Rules as data.** Keep numeric limits (hotel caps, fares, notice days) in a
  table that the policy agent reads as a tool. The numbers become exact, and
  the PDF stays as the source for explanations.

## 🔁 Protocol: use more of A2A

* **Structured artifacts.** Return the policy decision and the itinerary as A2A
  `data` parts (JSON with a schema) instead of Markdown text. The coordinator no
  longer needs a regular expression to read `DECISION`.
* **Multi-turn tasks.** Let the policy agent return `input-required`, for
  example "Which cost center?", and continue the same task with the same
  `taskId`. Use the same `contextId` for follow-up questions after a task
  completes.
* **Push notifications for approvals.** A manager approval can take hours. With
  push notifications, the agent calls the coordinator's webhook when the task
  changes state, so nothing waits on an open connection.
* **Streaming for users.** When the platforms support A2A streaming, stream the
  booking agent's progress to the chat page instead of polling `GetTask`.
* **Agent discovery and trust.** Publish Agent Cards in a central catalog, and
  verify signed Agent Cards before calling an agent.

## 📈 Observability: one trace across clouds

The [observability guide](../observability/README.md) already shows how to get
one [OpenTelemetry](https://opentelemetry.io/docs/) trace across all three
agents. To make it production-grade:

* Turn tracing on by default in every environment, not only for demos.
* Build dashboards per agent: latency, error rate, task states, and token usage.
* Alert on failed or slow A2A tasks, and on policy decisions that change
  unexpectedly.
* Correlate the A2A `taskId` and `contextId` with trace IDs, so one search finds
  a request in Application Insights and Cloud Trace.
* Decide which prompt and response content may be logged, and redact personal
  data.

## ✅ Quality and safety

* **Evaluations.** Build a test set of trip requests with expected decisions and
  run it on every change with [Foundry evaluations](https://learn.microsoft.com/azure/ai-foundry/concepts/observability).
  Track groundedness (does the policy agent cite the policy?) and correctness.
* **Guardrails.** Add content filters and prompt-injection protection, especially
  for text that flows from one agent into another.
* **Regression tests.** Unit tests for the coordinator's routing and parsing,
  and contract tests that check each Agent Card and artifact format.
* **Human in the loop.** Require a person to confirm anything that spends money
  or books travel.

## ⚙️ Operations

* **CI/CD.** Deploy all three agents from GitHub Actions with OIDC sign-in to
  Azure and Google Cloud, so no deployment secrets are stored.
* **Private networking.** Put the coordinator, Foundry, and Search behind
  private endpoints, and keep storage inside a network security perimeter.
* **Resilience.** Timeouts, retries with backoff, and circuit breakers on every
  A2A call, plus a clear message to the user when an agent is unavailable.
* **Cost controls.** Budgets and alerts per cloud, token limits per request, and
  scale-to-zero where cold starts are acceptable.
* **Versioning.** Version Agent Cards and artifact formats, and roll out new
  agent versions gradually, for example with Container Apps revisions.
