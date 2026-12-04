---
title: Offline replay of a recorded run
description: Replay real A2A runs of the travel assistant in the browser, step by step, without a network connection or cloud resources
ms.date: 2026-12-04
ms.topic: how-to
keywords:
  - a2a
  - replay
  - demo
estimated_reading_time: 4
---

## What this is

`replay.html` is a single offline page that plays back real runs of the
coordinator. It animates every message between the Employee, the Travel
Coordinator, the Policy agent on [Microsoft Foundry](https://learn.microsoft.com/azure/ai-foundry/agents/overview), [Google STS](https://docs.cloud.google.com/iam/docs/reference/sts/rest), and the
Booking agent on [Vertex AI Agent Engine](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/agent-engine/overview). The Inspector shows the exact payload
of each step: [Agent Cards](https://a2a-protocol.org/latest/topics/agent-discovery/), [SendMessage](https://a2a-protocol.org/latest/specification/) calls, [Task](https://a2a-protocol.org/latest/topics/key-concepts/) states, and [Artifacts](https://a2a-protocol.org/latest/topics/key-concepts/).

It's a good way to understand [A2A](https://a2a-protocol.org) before you deploy anything. Open the page
and step through a run.

| File                   | Purpose                                                                |
|------------------------|------------------------------------------------------------------------|
| `replay.html`          | The replay page. Open it directly in a browser, no server needed       |
| `recordings.sample.js` | Three sample runs with placeholder resource IDs, committed to the repo |
| `record_demo.py`       | Records your own runs into `recordings.js`                             |
| `recordings.js`        | Your own recordings. Ignored by git because it contains your cloud IDs |

## Try it with the sample

Open `demo/replay.html` in a browser. Without a `recordings.js`, the page uses
`recordings.sample.js`. The sample comes from real runs, with resource IDs
replaced by placeholders such as `YOUR_GCP_PROJECT_ID`,
`YOUR-FOUNDRY-RESOURCE`, and `YOUR_AGENT_ENGINE_ID`.

| Key          | Action                                     |
|--------------|--------------------------------------------|
| Space        | Play or pause                              |
| Right / Left | Next or previous step                      |
| R            | Restart                                    |
| 1 / 2 / 3    | Approved / conditions / rejected scenario  |

Keep **Pause on Agent Cards & Artifacts** ticked to stop automatically at
each Agent Card discovery and each returned Artifact. Click any line in
**Recorded trace** to inspect that payload.

## Record your own runs

Deploy the agents first (see the [main README](../README.md)), then record
against your coordinator:

```bash
# Deployed coordinator (URL from azd)
python demo/record_demo.py

# Or a coordinator running locally, for example when the deployed one requires Entra ID sign-in
uv run uvicorn agents.coordinator_langgraph.app:app --port 8000
python demo/record_demo.py --url http://localhost:8000

# Re-record a single scenario
python demo/record_demo.py --only rejected
```

The script writes `demo/recordings.js`, which takes precedence over the sample.
The scenarios live at the top of `record_demo.py`, so you can change the trip
requests to match your own policy and flights.

> [!IMPORTANT]
> `recordings.js` contains your real resource IDs, such as your Google Cloud
> project, Agent Engine ID, Foundry endpoint, and Entra app ID. It never
> contains tokens, but keep it out of public repos. The `.gitignore` already
> excludes it.
