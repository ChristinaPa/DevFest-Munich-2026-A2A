---
title: A2A Corporate Travel Assistant
description: Demo from my DevFest Munich 2026 talk. A LangGraph agent on Azure Container Apps, a Microsoft Foundry agent, and a Google ADK agent on Vertex AI Agent Engine work together over the Agent2Agent (A2A) protocol.
---

## ✈️ A2A Corporate Travel Assistant

[![A2A](https://img.shields.io/badge/protocol-A2A%201.0-6f42c1)](https://a2a-protocol.org)
[![Python](https://img.shields.io/badge/python-3.11%2B-3776ab)](https://www.python.org)
[![Azure](https://img.shields.io/badge/Microsoft-Azure-0078d4)](https://azure.microsoft.com)
[![Google Cloud](https://img.shields.io/badge/Google-Cloud-34a853)](https://cloud.google.com)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![DevFest Munich 2026](https://img.shields.io/badge/DevFest-Munich%202026-4285f4)](https://devfestmunich.de)

> Three agents. Three frameworks. Two clouds. One trip to Munich. 🥨

> [!NOTE]
> 🎤 **Built for [DevFest Munich 2026](https://devfestmunich.de)**, "Munich Innovates: AI, Cloud & Beyond".
> This is the demo from the talk **From MCP to A2A**,
> Saturday, December 5, 2026, at Google Munich (Safety Engineering Center).
>
> DevFest Munich is a community conference organized by GDG Munich and GDG Cloud
> Munich: a full day of talks, hands-on workshops, and live app building for
> developers, students, researchers, and engineering leaders. The talk explores
> how the Agent2Agent (A2A) protocol differs from the [Model Context Protocol](https://modelcontextprotocol.io/docs/getting-started/intro)
> (MCP), and shows agents built with [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview), [Google ADK](https://google.github.io/adk-docs/), and Microsoft Foundry
> working together across clouds.

You type one sentence: *"I'm speaking at a conference in Munich next week, budget EUR 1,200."*
About 30 seconds later you have a policy decision, flights, a hotel, and a
friendly reply. Behind the scenes, three agents that have never seen each
other's code just negotiated your trip across Microsoft Azure and Google Cloud
using the [Agent2Agent (A2A) protocol](https://a2a-protocol.org).

> [!IMPORTANT]
> This is a demo, not a production system. It's a learning exercise that
> shows how agents built with different frameworks, on different clouds, can
> work together over A2A. The travel policy, flights, and hotels are made up,
> and nothing gets booked. If you build on it, add your own error handling,
> security review, monitoring, and testing first. Ideas for that are in
> [docs/enterprise-ideas.md](docs/enterprise-ideas.md).

## 🎭 Meet the cast

| Agent                 | Built with          | Lives on                                                                                                   | Job                                                  |
|-----------------------|---------------------|------------------------------------------------------------------------------------------------------------|------------------------------------------------------|
| 🧭 Travel Coordinator | LangGraph           | [Azure Container Apps](https://learn.microsoft.com/azure/container-apps/overview)                          | Talks to the employee and runs the show              |
| 📜 Travel Policy      | Microsoft Foundry   | [Foundry Agent Service](https://learn.microsoft.com/azure/ai-foundry/agents/overview)                      | Reads the rulebook and says yes, yes-but, or no      |
| 🛫 Booking            | Google ADK + Gemini | [Vertex AI Agent Engine](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/agent-engine/overview) | Hunts for flights and a hotel within the limits      |

Why split it up? Because that's how real companies work. HR owns the travel
policy, the travel desk owns booking, and a platform team owns the assistant.
Each team picks its own stack. A2A lets their agents cooperate without sharing
code, frameworks, or even a cloud.

## 🗺️ The big picture

```mermaid
flowchart LR
    U(["👩‍💼 Employee"])

    subgraph AZ["☁️ Microsoft Azure"]
        direction TB
        C["🧭 <b>Travel Coordinator</b><br/>LangGraph · Container Apps"]
        LLM[("🧠 Foundry model<br/>gpt-4.1-mini")]
        P["📜 <b>Travel Policy agent</b><br/>Foundry Prompt agent"]
        KB[("📄 travel_policy.pdf<br/>Foundry IQ")]
    end

    subgraph GC["☁️ Google Cloud"]
        direction TB
        B["🛫 <b>Booking agent</b><br/>ADK · Agent Engine"]
        G[("✨ Gemini")]
        T[["🧰 search_flights<br/>search_hotels"]]
        STS{{"🔁 Google STS<br/>Workload Identity Federation"}}
    end

    U -- "1️⃣ POST /trip" --> C
    C -. "extract trip,<br/>write reply" .-> LLM
    C == "2️⃣ A2A · JSON-RPC<br/>🔑 Entra ID token" ==> P
    P --- KB
    C == "4️⃣ A2A · HTTP+JSON<br/>🔑 Google token" ==> B
    C -. "3️⃣ swap Entra token<br/>for a Google token" .-> STS
    B --- G
    B --- T

    classDef azure fill:#e6f2fb,stroke:#0078d4,stroke-width:2px,color:#003a6c
    classDef google fill:#e9f6ec,stroke:#34a853,stroke-width:2px,color:#0d4a1f
    classDef support fill:#ffffff,stroke:#8a8a8a,stroke-dasharray:4 3,color:#333
    classDef person fill:#fff4ce,stroke:#c19c00,stroke-width:2px,color:#4d3d00

    class C,P azure
    class B google
    class LLM,KB,G,T,STS support
    class U person

    style AZ fill:#0078d408,stroke:#0078d4,stroke-dasharray:6 4
    style GC fill:#34a85308,stroke:#34a853,stroke-dasharray:6 4
```

The fun part: none of the agents know how the others are built. The
coordinator only knows where their **[Agent Cards](https://a2a-protocol.org/latest/topics/agent-discovery/)** live, and the cards tell it
everything else.

## 🎬 One request, start to finish

```mermaid
sequenceDiagram
    actor E as 👩‍💼 Employee
    participant C as 🧭 Coordinator
    participant P as 📜 Policy agent
    participant B as 🛫 Booking agent

    E->>C: "Munich, 14-16 Dec, EUR 1,200"
    C->>P: Is this trip allowed?
    P-->>C: APPROVED, with limits
    C->>B: Find flights and a hotel within these limits
    B-->>C: Itinerary
    C-->>E: Friendly reply with the plan
```

Each arrow to an agent is an A2A call: the coordinator reads the agent's
**Agent Card**, sends a message, and gets back a **[Task](https://a2a-protocol.org/latest/topics/key-concepts/)** with the answer as an
**[Artifact](https://a2a-protocol.org/latest/topics/key-concepts/)**.

> [!TIP]
> The decision after the policy check is plain Python, not an LLM guess. If the
> policy says `REJECTED`, the booking agent is never called. A whole cloud gets
> skipped by one `if`.

## 🧠 Inside the coordinator

The coordinator is a small LangGraph graph. Two nodes use its own LLM, two
nodes call other agents over A2A, and one conditional edge decides the route.

```mermaid
flowchart LR
    S((start)) --> X["🧠 extract_trip<br/><i>LLM: free text → TripRequest</i>"]
    X --> P["📜 check_policy<br/><i>A2A → Foundry</i>"]
    P -- "APPROVED /<br/>APPROVED_WITH_CONDITIONS" --> F["🛫 find_options<br/><i>A2A → Agent Engine</i>"]
    P -- "REJECTED" --> A
    F --> A["✍️ compose_answer<br/><i>LLM: friendly reply</i>"]
    A --> E((end))

    classDef llm fill:#fff4ce,stroke:#c19c00,color:#4d3d00
    classDef azure fill:#e6f2fb,stroke:#0078d4,color:#003a6c
    classDef google fill:#e9f6ec,stroke:#34a853,color:#0d4a1f
    class X,A llm
    class P azure
    class F google
```

| File                                         | What to look at                                                                                                                                                                                        |
|----------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `agents/coordinator_langgraph/graph.py`      | The four nodes, the conditional edge, and the two Agent Card URLs                                                                                                                                      |
| `agents/coordinator_langgraph/a2a_client.py` | `discover()` reads a card, `ask()` sends a message and polls the task until it ends                                                                                                                    |
| `agents/coordinator_langgraph/auth.py`       | [Entra ID](https://learn.microsoft.com/entra/fundamentals/whatis) for Foundry, [Workload Identity Federation](https://docs.cloud.google.com/iam/docs/workload-identity-federation) for Google, no keys |

## 🔐 Zero secrets, zero key files

No API keys. No JSON key files. Nothing to rotate, nothing to leak.

* The coordinator calls Foundry with an Azure [managed identity](https://learn.microsoft.com/entra/identity/managed-identities-azure-resources/overview) (Entra ID).
* To reach Google Cloud, that same identity gets an Entra token, and [Google STS](https://docs.cloud.google.com/iam/docs/reference/sts/rest) trades it for a short-lived Google token. That's Workload Identity Federation, and Google IAM decides what the identity may do.
* The booking agent calls Gemini with Agent Engine's own Google identity.

```mermaid
sequenceDiagram
    participant C as Coordinator
    participant E as Entra ID
    participant S as Google STS
    participant V as Agent Engine
    C->>E: token for the WIF audience (managed identity)
    E-->>C: signed JWT
    C->>S: exchange JWT
    Note over S: checks signature, issuer, audience, tenant
    S-->>C: Google access token (about 1 hour)
    C->>V: A2A call with the Google token
```

## 🧩 How much A2A code does this take

Less than you'd think.

| Agent         | The A2A part                                                                      | Where                                          |
|---------------|-----------------------------------------------------------------------------------|------------------------------------------------|
| 📜 Policy      | One `PATCH` that publishes an Agent Card and switches on the `a2a` protocol       | `agents/policy_foundry/setup_foundry_agent.py` |
| 🛫 Booking     | An `AgentExecutor` around the ADK agent, plus `A2aAgent(...)` for hosting         | `agents/booking_adk/a2a_agent.py`              |
| 🧭 Coordinator | `discover()` and `ask()`, about 150 lines with polling, retries, and card caching | `agents/coordinator_langgraph/a2a_client.py`   |

Foundry speaks [JSON-RPC](https://www.jsonrpc.org/specification), Agent Engine speaks HTTP+JSON. Same protocol,
different dialects, and the A2A SDK picks the right one from each card.

## 🚀 Run it yourself

You'll need:

* An Azure subscription with a Foundry project and a chat model deployment
* A Google Cloud project with paid billing (Gemini on Vertex AI isn't available on free-trial accounts)
* The Azure CLI, `azd`, `gcloud`, and Python 3.11+ with [uv](https://docs.astral.sh/uv/)

1. Create the policy agent in Foundry and turn on A2A:

   ```bash
   az login
   uv run python -m agents.policy_foundry.setup_foundry_agent
   ```

   This version grounds the agent in `travel_policy.md` with File Search. The live
   demo uses the Foundry IQ version instead, which reads the policy PDF from Blob
   Storage: see [the Foundry IQ setup](docs/deployment.md#foundry-iq-variant-policy-pdf-in-blob-storage).

2. Deploy the booking agent to Agent Engine ([Cloud Build](https://docs.cloud.google.com/build/docs/overview) does the work):

   ```bash
   gcloud builds submit --config agents/booking_adk/cloudbuild.yaml --region europe-west4 .
   ```

3. Deploy the coordinator to Container Apps:

   ```bash
   azd up
   ```

4. Book yourself a trip. Open the coordinator URL (`azd env get-value COORDINATOR_URL`)
   in a browser for the chat page, which shows each step live while the agents
   work. Or call the API:

   ```bash
   curl -X POST "$(azd env get-value COORDINATOR_URL)/trip" \
     -H "Content-Type: application/json" \
     -d '{"request": "I am Christina from Berlin. I am speaking at a conference in Munich, 2026-12-14 to 2026-12-16. Budget EUR 1,200."}'
   ```

> [!NOTE]
> The one-time Workload Identity Federation setup, and how to protect the
> coordinator with [Entra ID sign-in](https://learn.microsoft.com/azure/container-apps/authentication), are in [docs/deployment.md](docs/deployment.md).

### 💻 Run the coordinator on your machine

After steps 1 and 2, you can run the coordinator locally against the deployed
agents. Copy `.env.example` to `.env` and fill it in, then:

```bash
az login
gcloud auth application-default login
uv run uvicorn agents.coordinator_langgraph.app:app --port 8000
```

Open <http://localhost:8000> for the chat page. Some trips to try (the sample
flights and hotels only cover trips to Munich):

* *I'm Jonas from the Berlin office, speaking at the Contoso Partner Summit in Munich, 2026-12-14 to 2026-12-16. Budget EUR 900.*
* *I'm Lukas from the Vienna office, travelling to Munich for a team workshop from 2026-12-14 to 2026-12-15. Budget EUR 600.*

| Endpoint            | What it returns                                                    |
|---------------------|--------------------------------------------------------------------|
| `GET /`             | Chat page with live progress                                       |
| `POST /trip`        | The final answer as JSON; add `?trace=true` for every step         |
| `POST /trip/stream` | Each step as one JSON line while it happens, then the final answer |
| `GET /healthz`      | Health check                                                       |

## 🗂️ What's in the box

```text
agents/
  policy_foundry/          Foundry agent: policy document + setup script
  booking_adk/             ADK agent with its tools, A2A wrapper, Agent Engine deployment
  coordinator_langgraph/   LangGraph graph, A2A client, auth, FastAPI app, chat page
infra/                     Bicep for the Azure side (azd)
docs/                      deployment guide, A2A notes
observability/             OpenTelemetry tracing across all three agents (opt-in)
demo/                      offline replay of recorded runs, step by step in the browser
```

## 📚 Keep exploring

* [Deployment and credentials](docs/deployment.md)
* [How A2A is used here](docs/a2a-protocol.md)
* [Tracing across all three agents](observability/README.md)
* [Offline replay of a recorded run](demo/README.md)
* [Ideas to make it enterprise-ready](docs/enterprise-ideas.md)
* [The A2A protocol](https://a2a-protocol.org)

The travel policy, flights, and hotels are made up. Nothing gets booked, and
nobody's expense report gets rejected. 😉

Licensed under the [MIT License](LICENSE).
