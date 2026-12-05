---
title: Agents
description: The three agents of the A2A travel assistant, one folder per agent, each built with a different framework and hosted on a different platform
---

## 🤖 The agents

Each folder is one agent, owned by a different imaginary team, built with a
different framework, and hosted on a different platform. They only talk to each
other over [A2A](https://a2a-protocol.org).

| Folder                                             | Agent                 | Built with                                                            | Runs on                                                                                                    |
|----------------------------------------------------|-----------------------|-----------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------|
| [`policy_foundry/`](policy_foundry/)               | 📜 Travel Policy      | Microsoft Foundry                                                     | [Foundry Agent Service](https://learn.microsoft.com/azure/ai-foundry/agents/overview)                      |
| [`booking_adk/`](booking_adk/)                     | 🛫 Booking            | [Google ADK](https://google.github.io/adk-docs/) + Gemini             | [Vertex AI Agent Engine](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/agent-engine/overview) |
| [`coordinator_langgraph/`](coordinator_langgraph/) | 🧭 Travel Coordinator | [LangGraph](https://docs.langchain.com/oss/python/langgraph/overview) | [Azure Container Apps](https://learn.microsoft.com/azure/container-apps/overview)                          |

## 📜 `policy_foundry/`

| File                        | What it does                                                                                                                                                                                                                                            |
|-----------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `travel_policy.md`          | The company travel policy in Markdown, the knowledge source of the File Search agent                                                                                                                                                                    |
| `travel_policy.pdf`         | The same policy as a PDF, uploaded to Blob Storage for the Foundry IQ agent                                                                                                                                                                             |
| `setup_foundry_agent.py`    | Creates the Foundry Prompt agent with [File Search](https://learn.microsoft.com/azure/ai-foundry/agents/how-to/tools/file-search), then publishes its [Agent Card](https://a2a-protocol.org/latest/topics/agent-discovery/) and turns on A2A            |
| `setup_foundry_iq_agent.py` | Creates the Foundry IQ variant used in the live demo: a [Foundry IQ](https://learn.microsoft.com/azure/foundry/agents/how-to/foundry-iq-connect) knowledge base over the PDF in Blob Storage, connected to the agent over MCP, with the same Agent Card |

## 🛫 `booking_adk/`

| File                     | What it does                                                                                                             |
|--------------------------|--------------------------------------------------------------------------------------------------------------------------|
| `agent.py`               | The ADK agent: Gemini, instructions, and the `search_flights` / `search_hotels` tools                                    |
| `a2a_agent.py`           | The A2A wrapper: Agent Card plus an `AgentExecutor` that runs the ADK agent per A2A task                                 |
| `deploy_agent_engine.py` | Creates or updates the agent on Vertex AI Agent Engine                                                                   |
| `cloudbuild.yaml`        | Runs the deployment in [Cloud Build](https://docs.cloud.google.com/build/docs/overview) with a dedicated service account |

## 🧭 `coordinator_langgraph/`

| File               | What it does                                                                                                                                                                                                  |
|--------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `graph.py`         | The LangGraph workflow: extract the trip, check policy, find options, reply                                                                                                                                   |
| `a2a_client.py`    | Generic A2A client: `discover()` reads an Agent Card, `ask()` sends a message and waits for the task                                                                                                          |
| `auth.py`          | Keyless tokens: [Entra ID](https://learn.microsoft.com/entra/fundamentals/whatis) for Foundry, [Workload Identity Federation](https://docs.cloud.google.com/iam/docs/workload-identity-federation) for Google |
| `app.py`           | FastAPI entry point used on Container Apps: `POST /trip`, `POST /trip/stream`, and the chat page                                                                                                              |
| `ui.html`          | Chat page served at `/`, shows each step live while the agents work                                                                                                                                           |
| `main.py`          | Command-line entry point for running the graph locally                                                                                                                                                        |
| `trace.py`         | Records each step of a request, returned by `POST /trip?trace=true`                                                                                                                                           |
| `Dockerfile`       | Container image for Container Apps                                                                                                                                                                            |
| `requirements.txt` | Python packages for the container image                                                                                                                                                                       |

> [!TIP]
> Want the A2A bits only? Read `setup_foundry_agent.py` (`enable_a2a`),
> `a2a_agent.py`, and `a2a_client.py`. That's the whole protocol story.
