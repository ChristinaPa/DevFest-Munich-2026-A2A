---
title: How A2A Works in This Demo
description: The Agent2Agent concepts this demo uses and where they show up in the code
---

## A2A in two sentences

[A2A](https://a2a-protocol.org) is an open protocol for agents to discover each
other and hand off work over HTTP. [MCP](https://modelcontextprotocol.io/docs/getting-started/intro) connects an agent to tools; A2A connects
an agent to other agents that reason on their own.

## The concepts, mapped to code

| Concept                                                               | What it is                                                                           | Where                                                         |
|-----------------------------------------------------------------------|--------------------------------------------------------------------------------------|---------------------------------------------------------------|
| [Agent Card](https://a2a-protocol.org/latest/topics/agent-discovery/) | JSON describing the agent, its skills, its URL                                       | `AGENT_CARD` in `setup_foundry_agent.py`, `BOOKING_SKILL` in `a2a_agent.py` |
| Discovery                                                             | Client fetches the card                                                              | `discover()` in `a2a_client.py`                               |
| [Message](https://a2a-protocol.org/latest/topics/key-concepts/)       | One turn, made of parts (text, data, files)                                          | `new_text_message()` in `a2a_client.py`                       |
| [Task](https://a2a-protocol.org/latest/topics/key-concepts/)          | Unit of work with an ID and a state                                                  | `BookingAgentExecutor.execute()`                              |
| [Artifact](https://a2a-protocol.org/latest/topics/key-concepts/)      | The output of a task                                                                 | `updater.add_artifact()` in `a2a_agent.py`                    |
| [Protocol binding](https://a2a-protocol.org/latest/specification/)    | Wire format: [JSON-RPC](https://www.jsonrpc.org/specification), HTTP+JSON, or gRPC   | `supported_protocol_bindings` in `a2a_client.py`              |
| Auth                                                                  | Each server enforces its own scheme                                                  | `auth.py`                                                     |

## One call, end to end

1. `discover(card_url, auth)` fetches the card with a bearer token. That's an
   [Entra ID](https://learn.microsoft.com/entra/fundamentals/whatis) token for [Foundry](https://learn.microsoft.com/azure/ai-foundry/agents/overview), or a Google token for [Agent Engine](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/agent-engine/overview).
2. `create_client(card)` picks a binding both sides support. Foundry offers
   JSON-RPC and Agent Engine offers HTTP+JSON.
3. `send_message()` posts one text message. Neither platform streams today, so
   it's a plain request and response.
4. Foundry answers with a completed Task right away. Agent Engine may return a
   Task that is still running.
5. If the Task isn't finished, the client polls `GetTask` until it's
   `COMPLETED`, `FAILED`, `REJECTED`, or `CANCELED`, then reads the artifacts.

## Two ways to host an A2A server

* **Foundry: no code.** Enable the `a2a` protocol on an existing agent and
  publish a card (`enable_a2a()` in `setup_foundry_agent.py`). Foundry serves
  the endpoint and checks Entra ID.
* **Agent Engine: a small template.** Write an `AgentExecutor` that runs the [ADK](https://google.github.io/adk-docs/)
  agent, wrap it in `A2aAgent` with a card, and deploy. Agent Engine serves the
  endpoint and checks Google IAM.

## Why not just call a REST API

* Clients only need a card URL; everything else is discovered.
* The [task lifecycle](https://a2a-protocol.org/latest/specification/) handles long-running work, and `INPUT_REQUIRED` covers human-in-the-loop.
* The coordinator doesn't care that one agent is Foundry on Azure and the other is ADK on Google Cloud.
